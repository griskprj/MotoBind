"""One-time, guarded migration from legacy maintenance tables to maintenance v2.

Run from the backend directory:
    python scripts/migrate_legacy_maintenance.py          # dry run
    python scripts/migrate_legacy_maintenance.py --apply  # persist changes

The script intentionally refuses to run when v2 records already exist. This
prevents mixing a partial/manual v2 history with imported legacy data.
"""
import argparse
import json
import os
import sys
from collections import Counter
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app
from app.extensions import db
from app.models.maintenance import Maintenance
from app.models.maintenance_event import (
    MaintenanceEvent,
    WorkKind as LegacyWorkKind,
)
from app.models.maintenance_v2 import (
    MaintenanceRecord,
    MaintenanceRecordStatus,
    MaintenanceRecordWork,
    MaintenanceWorkKind,
    MaintenanceWorkStatus,
    MaintenanceScheduleMode,
)
from app.models.motorcycle import Motorcycle


KIND_TITLES = {
    LegacyWorkKind.REPLACE: "Замена",
    LegacyWorkKind.INSPECT: "Осмотр",
    LegacyWorkKind.ADJUST: "Регулировка",
    LegacyWorkKind.REPAIR: "Ремонт",
    LegacyWorkKind.OTHER: "Другая работа",
}


def _safe_text(value, limit=None):
    if value is None:
        return None
    value = str(value)
    return value[:limit] if limit else value


def _legacy_maintenance_payload(item, motorcycle):
    completed = item.status == "completed"
    status = (
        MaintenanceRecordStatus.COMPLETED
        if completed
        else MaintenanceRecordStatus.PLANNED
    )
    comment_parts = []
    if item.description:
        comment_parts.append(item.description)
    if item.photo_url:
        comment_parts.append("Фото из старой записи: " + item.photo_url)

    work = MaintenanceRecordWork(
        title=_safe_text(item.title or "Обслуживание", 120),
        category=_safe_text(item.category or "other", 32),
        kind=MaintenanceWorkKind.OTHER,
        status=(
            MaintenanceWorkStatus.COMPLETED
            if completed
            else MaintenanceWorkStatus.PLANNED
        ),
        schedule_mode=MaintenanceScheduleMode.INHERIT,
        completed_date=item.completed_date if completed else None,
        completed_mileage=item.completed_mileage if completed else None,
        planned_date=item.planned_date if not completed else None,
        planned_mileage=item.planned_mileage if not completed else None,
        cost=max(item.cost or 0, 0),
    )
    record = MaintenanceRecord(
        motorcycle_id=motorcycle.id,
        user_id=item.author_id,
        title=_safe_text(item.title or "Обслуживание", 120),
        status=status,
        planned_date=item.planned_date if not completed else None,
        planned_mileage=item.planned_mileage if not completed else None,
        completed_date=item.completed_date if completed else None,
        completed_mileage=item.completed_mileage if completed else None,
        total_cost=max(item.cost or 0, 0),
        comment="\n\n".join(comment_parts) or None,
        created_at=item.created_at,
        updated_at=item.updated_at,
        works=[work],
    )
    return record


def _legacy_event_payload(event, motorcycle):
    works = []
    for old_work in event.works:
        kind = old_work.kind if old_work.kind in MaintenanceWorkKind.ALL else MaintenanceWorkKind.OTHER
        title = old_work.title or KIND_TITLES.get(kind, "Другая работа")
        works.append(
            MaintenanceRecordWork(
                component_id=old_work.component_id,
                title=_safe_text(title, 120),
                category="other",
                kind=kind,
                status=MaintenanceWorkStatus.COMPLETED,
                schedule_mode=MaintenanceScheduleMode.INHERIT,
                completed_date=event.date,
                completed_mileage=event.mileage,
                cost=max(old_work.cost or 0, 0),
                note=old_work.note,
                created_at=old_work.created_at,
                updated_at=old_work.created_at,
            )
        )

    # Keep an event with no child works visible in the new history.
    if not works:
        works.append(
            MaintenanceRecordWork(
                title="Обслуживание",
                category="other",
                kind=MaintenanceWorkKind.OTHER,
                status=MaintenanceWorkStatus.COMPLETED,
                schedule_mode=MaintenanceScheduleMode.INHERIT,
                completed_date=event.date,
                completed_mileage=event.mileage,
                cost=max(event.total_cost or 0, 0),
            )
        )

    return MaintenanceRecord(
        motorcycle_id=motorcycle.id,
        user_id=event.user_id,
        title="Обслуживание",
        status=MaintenanceRecordStatus.COMPLETED,
        completed_date=event.date,
        completed_mileage=event.mileage,
        total_cost=max(event.total_cost or 0, 0),
        comment=event.comment,
        created_at=event.created_at,
        updated_at=event.updated_at,
        works=works,
    )


def main():
    parser = argparse.ArgumentParser(description="Перенос старой истории обслуживания в MotoBind v2")
    parser.add_argument("--apply", action="store_true", help="Записать изменения в БД")
    args = parser.parse_args()

    app = create_app({"TESTING": True, "DISABLE_SCHEDULER": True})
    with app.app_context():
        existing_v2 = MaintenanceRecord.query.count()
        if existing_v2:
            raise SystemExit(
                f"Операция остановлена: в maintenance_records уже есть {existing_v2} записей. "
                "Автоматический перенос поверх новой истории запрещён."
            )

        summary = Counter()
        pending = []

        for old in Maintenance.query.order_by(Maintenance.id).yield_per(500):
            moto = db.session.get(Motorcycle, old.moto_id) if old.moto_id else None
            if not moto:
                summary["legacy_maintenance_skipped_no_motorcycle"] += 1
                continue
            if moto.owner_id != old.author_id:
                summary["legacy_maintenance_skipped_owner_mismatch"] += 1
                continue
            if (old.cost or 0) < 0:
                summary["legacy_maintenance_skipped_negative_cost"] += 1
                continue
            pending.append(_legacy_maintenance_payload(old, moto))
            summary["legacy_maintenance_migrated"] += 1

        for event in MaintenanceEvent.query.order_by(MaintenanceEvent.id).yield_per(500):
            moto = db.session.get(Motorcycle, event.motorcycle_id)
            if not moto:
                summary["legacy_event_skipped_no_motorcycle"] += 1
                continue
            if moto.owner_id != event.user_id:
                summary["legacy_event_skipped_owner_mismatch"] += 1
                continue
            if (event.total_cost or 0) < 0 or any((work.cost or 0) < 0 for work in event.works):
                summary["legacy_event_skipped_negative_cost"] += 1
                continue
            if any(
                work.component_id
                and (
                    not work.component
                    or work.component.motorcycle_id != moto.id
                )
                for work in event.works
            ):
                summary["legacy_event_skipped_invalid_component"] += 1
                continue
            pending.append(_legacy_event_payload(event, moto))
            summary["legacy_event_migrated"] += 1

        result = {
            "mode": "apply" if args.apply else "dry_run",
            "source_maintenance_rows": Maintenance.query.count(),
            "source_event_rows": MaintenanceEvent.query.count(),
            "target_rows_to_create": len(pending),
            "details": dict(summary),
        }

        if args.apply:
            try:
                db.session.add_all(pending)
                db.session.commit()
                result["created_records"] = len(pending)
            except Exception:
                db.session.rollback()
                raise
        else:
            db.session.rollback()

        print(json.dumps(result, ensure_ascii=False, indent=2, default=str))


if __name__ == "__main__":
    main()
