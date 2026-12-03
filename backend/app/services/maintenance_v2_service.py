from datetime import date, datetime, timedelta, timezone

from app.exceptions import ForbiddenError, NotFoundError, ValidationError
from app.extensions import db
from app.models.maintenance_v2 import (
    MaintenanceRecordAttachment,
    MaintenanceTemplate,
    MaintenanceRecord,
    MaintenanceRecordStatus,
    MaintenanceRecordWork,
    MaintenanceWorkKind,
    MaintenanceWorkStatus,
    MaintenanceScheduleMode,
    MaintenanceRecurrenceLink,
)
from app.models.motorcycle import Motorcycle
from app.models.maintenance import Maintenance
from app.models.maintenance_event import MaintenanceEvent, MaintenanceWork as LegacyMaintenanceWork, WorkKind as LegacyWorkKind
from app.models.motorcycle_component import MotorcycleComponent
from app.services.motorcycle_service import MotorcycleService


class MaintenanceV2Service:
    """Business logic for unified maintenance records."""

    @staticmethod
    def _parse_date(value, field_name):
        if value is None or value == "":
            return None
        if isinstance(value, date) and not isinstance(value, datetime):
            return value
        try:
            return datetime.strptime(value, "%Y-%m-%d").date()
        except (TypeError, ValueError):
            raise ValidationError(f"Некорректная дата {field_name}. Используйте ГГГГ-ММ-ДД")

    @staticmethod
    def _get_motorcycle(user_id, motorcycle_id):
        moto = db.session.get(Motorcycle, motorcycle_id)
        if not moto:
            raise NotFoundError("Мотоцикл не найден")
        if moto.owner_id != user_id:
            raise ForbiddenError("Вы не являетесь владельцем этого мотоцикла")
        return moto

    @staticmethod
    def _get_record(user_id, record_id):
        record = db.session.get(MaintenanceRecord, record_id)
        if not record:
            raise NotFoundError("Обслуживание не найдено")
        if record.user_id != user_id:
            raise ForbiddenError("Нет доступа к этому обслуживанию")
        return record

    @staticmethod
    def _resolve_component(moto_id, component_id):
        if component_id is None:
            return None
        component = db.session.get(MotorcycleComponent, component_id)
        if not component or component.motorcycle_id != moto_id:
            raise ValidationError("Компонент не принадлежит выбранному мотоциклу")
        return component

    @staticmethod
    def _serialize_work(work):
        return {
            "id": work.id,
            "record_id": work.record_id,
            "component_id": work.component_id,
            "title": work.title,
            "category": work.category,
            "kind": work.kind,
            "status": work.status,
            "schedule_mode": work.schedule_mode,
            "planned_date": work.planned_date.isoformat() if work.planned_date else None,
            "planned_mileage": work.planned_mileage,
            "completed_date": work.completed_date.isoformat() if work.completed_date else None,
            "completed_mileage": work.completed_mileage,
            "repeat_enabled": work.repeat_enabled,
            "repeat_interval_km": work.repeat_interval_km,
            "repeat_interval_days": work.repeat_interval_days,
            "cost": work.cost,
            "note": work.note,
            "source_work_id": work.source_work_id,
        }

    @classmethod
    def serialize(cls, record):
        return {
            "id": record.id,
            "motorcycle_id": record.motorcycle_id,
            "user_id": record.user_id,
            "title": record.title,
            "status": record.status,
            "planned_date": record.planned_date.isoformat() if record.planned_date else None,
            "planned_mileage": record.planned_mileage,
            "completed_date": record.completed_date.isoformat() if record.completed_date else None,
            "completed_mileage": record.completed_mileage,
            "total_cost": record.total_cost,
            "comment": record.comment,
            "source_record_id": record.source_record_id,
            "template_id": record.template_id,
            "created_at": record.created_at.isoformat() if record.created_at else None,
            "updated_at": record.updated_at.isoformat() if record.updated_at else None,
            "cancelled_at": record.cancelled_at.isoformat() if record.cancelled_at else None,
            "works": [cls._serialize_work(work) for work in record.works],
            "attachments": [cls.serialize_attachment(item) for item in record.attachments],
        }

    @staticmethod
    def serialize_attachment(attachment):
        return {
            "id": attachment.id,
            "record_id": attachment.record_id,
            "file_name": attachment.file_name,
            "mime_type": attachment.mime_type,
            "file_size": attachment.file_size,
            "created_at": attachment.created_at.isoformat() if attachment.created_at else None,
            "download_url": f"/api/backend/v2/maintenance-records/{attachment.record_id}/attachments/{attachment.id}/file",
        }

    @classmethod
    def list_attachments(cls, user_id, record_id):
        record = cls._get_record(user_id, record_id)
        return [cls.serialize_attachment(item) for item in record.attachments]

    @staticmethod
    def _delete_attachment_file(file_path):
        """Best-effort filesystem cleanup after the database transaction commits."""
        import os
        from flask import current_app

        if not file_path:
            return
        try:
            full_path = os.path.join(current_app.config["UPLOAD_FOLDER"], file_path)
            if os.path.isfile(full_path):
                os.remove(full_path)
        except OSError:
            # The database row is already removed; log the orphan for later cleanup.
            current_app.logger.exception(
                "Не удалось удалить файл вложения обслуживания: %s", file_path
            )

    @classmethod
    def add_attachment(cls, user_id, record_id, uploaded_file):
        import os
        import uuid
        from flask import current_app

        record = cls._get_record(user_id, record_id)
        if not uploaded_file or not uploaded_file.filename:
            raise ValidationError("Выберите файл")
        raw_name = os.path.basename((uploaded_file.filename or "").replace("\\", "/"))
        original_name = "".join(char for char in raw_name if char.isprintable()).strip()[:255] or "attachment"
        extension = original_name.rsplit(".", 1)[-1].lower() if "." in original_name else ""
        allowed = {"jpg", "jpeg", "png", "webp", "gif", "pdf"}
        if extension not in allowed:
            raise ValidationError("Можно прикреплять изображения JPG, PNG, WEBP, GIF и документы PDF")
        uploaded_file.stream.seek(0, os.SEEK_END)
        file_size = uploaded_file.stream.tell()
        uploaded_file.stream.seek(0)
        if file_size <= 0 or file_size > 10 * 1024 * 1024:
            raise ValidationError("Размер файла должен быть не более 10 МБ")
        if len(record.attachments) >= 10:
            raise ValidationError("К одной записи можно прикрепить не более 10 файлов")

        mime_type = uploaded_file.mimetype or "application/octet-stream"
        if extension == "pdf":
            if uploaded_file.stream.read(5) != b"%PDF-":
                raise ValidationError("Файл не является корректным PDF-документом")
        else:
            try:
                from PIL import Image
                uploaded_file.stream.seek(0)
                image = Image.open(uploaded_file.stream)
                image.verify()
                mime_type = "image/webp" if extension == "webp" else f"image/{'jpeg' if extension in ('jpg', 'jpeg') else extension}"
            except Exception:
                raise ValidationError("Файл изображения повреждён или имеет неверный формат")
        uploaded_file.stream.seek(0)

        relative_dir = os.path.join("maintenance_records", str(user_id), str(record_id))
        upload_dir = os.path.join(current_app.config["UPLOAD_FOLDER"], relative_dir)
        os.makedirs(upload_dir, exist_ok=True)
        stored_name = f"{uuid.uuid4().hex}.{extension}"
        relative_path = os.path.join(relative_dir, stored_name).replace(os.sep, "/")
        absolute_path = os.path.join(current_app.config["UPLOAD_FOLDER"], relative_path)
        try:
            uploaded_file.save(absolute_path)
        except Exception:
            cls._delete_attachment_file(relative_path)
            raise

        attachment = MaintenanceRecordAttachment(
            record_id=record.id, user_id=user_id, file_name=original_name,
            file_path=relative_path, mime_type=mime_type, file_size=file_size,
        )
        db.session.add(attachment)
        try:
            db.session.commit()
        except Exception:
            db.session.rollback()
            cls._delete_attachment_file(relative_path)
            raise
        return cls.serialize_attachment(attachment)

    @classmethod
    def get_attachment_file(cls, user_id, record_id, attachment_id):
        from app.models.maintenance_v2 import MaintenanceRecordAttachment
        cls._get_record(user_id, record_id)
        attachment = MaintenanceRecordAttachment.query.filter_by(
            id=attachment_id, record_id=record_id, user_id=user_id,
        ).first()
        if not attachment:
            raise NotFoundError("Вложение не найдено")
        return attachment

    @classmethod
    def delete_attachment(cls, user_id, record_id, attachment_id):
        attachment = cls.get_attachment_file(user_id, record_id, attachment_id)
        path = attachment.file_path
        db.session.delete(attachment)
        try:
            db.session.commit()
        except Exception:
            db.session.rollback()
            raise
        cls._delete_attachment_file(path)

    @classmethod
    def create(cls, user_id, payload):
        moto = cls._get_motorcycle(user_id, payload["motorcycle_id"])
        works_data = payload.get("works") or []
        if not works_data:
            raise ValidationError("Добавьте хотя бы одну работу")

        title = (payload.get("title") or "").strip()
        if not title:
            raise ValidationError("Название обслуживания обязательно")

        status = payload.get("status", MaintenanceRecordStatus.PLANNED)
        if status not in (MaintenanceRecordStatus.PLANNED, MaintenanceRecordStatus.COMPLETED):
            raise ValidationError("Недопустимый статус нового обслуживания")

        record_date = cls._parse_date(payload.get("planned_date"), "планирования")
        record_mileage = payload.get("planned_mileage")
        cls._validate_mileage(record_mileage, "Плановый пробег")
        if status == MaintenanceRecordStatus.COMPLETED and (record_date or record_mileage is not None):
            raise ValidationError("Для выполненного обслуживания используйте фактические данные отдельных работ")
        if status == MaintenanceRecordStatus.PLANNED and any(
            item.get("completed_date") or item.get("completed_mileage") is not None
            for item in works_data
        ):
            raise ValidationError("В плановом обслуживании нельзя указывать фактические данные")
        if status == MaintenanceRecordStatus.COMPLETED and any(not item.get("completed_date") for item in works_data):
            raise ValidationError("Для каждой выполненной работы укажите фактическую дату")

        template_id = payload.get("template_id")
        if template_id is not None:
            template = db.session.get(MaintenanceTemplate, template_id)
            if not template or template.user_id != user_id:
                raise ValidationError("Шаблон обслуживания не найден")
            if template.motorcycle_id is not None and template.motorcycle_id != moto.id:
                raise ValidationError("Шаблон предназначен для другого мотоцикла")

        record = MaintenanceRecord(
            motorcycle_id=moto.id,
            user_id=user_id,
            title=title,
            status=status,
            planned_date=record_date,
            planned_mileage=record_mileage,
            total_cost=0,
            comment=payload.get("comment"),
            template_id=payload.get("template_id"),
            source_record_id=payload.get("source_record_id"),
        )
        db.session.add(record)
        db.session.flush()

        for item in works_data:
            cls._add_work(
                record,
                item,
                completed=(status == MaintenanceRecordStatus.COMPLETED),
            )

        record.total_cost = sum(work.cost or 0 for work in record.works)
        if status == MaintenanceRecordStatus.COMPLETED:
            db.session.flush()
            dates = [work.completed_date for work in record.works if work.completed_date]
            mileages = [work.completed_mileage for work in record.works]
            record.completed_date = max(dates) if dates else None
            record.completed_mileage = max(mileages) if mileages and all(value is not None for value in mileages) else None
            for work, item in zip(record.works, works_data):
                cls._sync_component_for_work(work, item.get("component_sync"))
            if record.completed_mileage is not None and record.completed_mileage > (moto.mileage or 0):
                MotorcycleService.set_mileage(moto, record.completed_mileage)
            cls._generate_recurrence(record)

        db.session.commit()
        return record

    @classmethod
    def _add_work(cls, record, item, source_work_id=None, completed=False):
        title = (item.get("title") or "").strip()
        if not title:
            raise ValidationError("У каждой работы должно быть название")

        kind = item.get("kind") or MaintenanceWorkKind.OTHER
        if kind not in MaintenanceWorkKind.ALL:
            raise ValidationError("Недопустимый тип работы")

        schedule_mode = item.get("schedule_mode") or MaintenanceScheduleMode.INHERIT
        if schedule_mode not in MaintenanceScheduleMode.ALL:
            raise ValidationError("Недопустимый режим срока")

        component = cls._resolve_component(record.motorcycle_id, item.get("component_id"))
        planned_date = cls._parse_date(item.get("planned_date"), "работы")
        planned_mileage = item.get("planned_mileage")
        if schedule_mode == MaintenanceScheduleMode.INHERIT:
            planned_date = record.planned_date
            planned_mileage = record.planned_mileage
        cls._validate_mileage(planned_mileage, "Плановый пробег")

        cost = item.get("cost", 0) or 0
        repeat_km = item.get("repeat_interval_km")
        repeat_days = item.get("repeat_interval_days")
        if cost < 0:
            raise ValidationError("Стоимость не может быть отрицательной")
        if repeat_km is not None and repeat_km <= 0:
            raise ValidationError("Интервал по пробегу должен быть больше нуля")
        if repeat_days is not None and repeat_days <= 0:
            raise ValidationError("Интервал по дням должен быть больше нуля")
        if item.get("repeat_enabled") and repeat_km is None and repeat_days is None:
            raise ValidationError("Для повторения укажите интервал по пробегу или времени")

        completed_date = cls._parse_date(item.get("completed_date"), "выполнения") if completed else None
        completed_mileage = item.get("completed_mileage") if completed else None
        cls._validate_mileage(completed_mileage, "Фактический пробег")
        if completed and item.get("repeat_enabled"):
            if item.get("repeat_interval_days") and completed_date is None:
                raise ValidationError("Для повторения по времени укажите фактическую дату")
            if item.get("repeat_interval_km") and completed_mileage is None:
                raise ValidationError("Для повторения по пробегу укажите фактический пробег")

        work = MaintenanceRecordWork(
            record_id=record.id,
            component_id=component.id if component else None,
            title=title,
            category=(item.get("category") or "other"),
            kind=kind,
            status=MaintenanceWorkStatus.COMPLETED if completed else MaintenanceWorkStatus.PLANNED,
            schedule_mode=schedule_mode,
            planned_date=planned_date,
            planned_mileage=planned_mileage,
            completed_date=completed_date,
            completed_mileage=completed_mileage,
            repeat_enabled=bool(item.get("repeat_enabled", False)),
            repeat_interval_km=repeat_km,
            repeat_interval_days=repeat_days,
            cost=cost,
            note=item.get("note"),
            source_work_id=source_work_id,
        )
        db.session.add(work)
        return work

    @staticmethod
    def _validate_mileage(value, label):
        if value is not None and (not isinstance(value, int) or value < 0):
            raise ValidationError(f"{label} должен быть неотрицательным целым числом")

    @classmethod
    def history_for_motorcycle(cls, user_id, motorcycle_id):
        """Return a normalized, read-only timeline from all maintenance generations."""
        moto = cls._get_motorcycle(user_id, motorcycle_id)
        entries = []

        records = (
            MaintenanceRecord.query
            .filter_by(user_id=user_id, motorcycle_id=motorcycle_id, status=MaintenanceRecordStatus.COMPLETED)
            .order_by(MaintenanceRecord.completed_date.desc(), MaintenanceRecord.id.desc())
            .all()
        )
        for record in records:
            completed_works = [work for work in record.works if work.status == MaintenanceWorkStatus.COMPLETED]
            date_value = record.completed_date or max(
                (work.completed_date for work in completed_works if work.completed_date),
                default=None,
            )
            mileage_values = [work.completed_mileage for work in completed_works]
            mileage_value = record.completed_mileage
            if mileage_value is None and mileage_values and all(value is not None for value in mileage_values):
                mileage_value = max(mileage_values)
            entries.append({
                "id": f"record-{record.id}",
                "source": "record",
                "source_id": record.id,
                "date": date_value.isoformat() if date_value else None,
                "mileage": mileage_value,
                "title": record.title,
                "total_cost": record.total_cost or sum(work.cost or 0 for work in completed_works),
                "comment": record.comment,
                "works": [{
                    "id": work.id,
                    "component_id": work.component_id,
                    "title": work.title,
                    "kind": work.kind,
                    "cost": work.cost or 0,
                    "note": work.note,
                    "date": work.completed_date.isoformat() if work.completed_date else None,
                    "mileage": work.completed_mileage,
                } for work in completed_works],
                "created_at": record.created_at.isoformat() if record.created_at else None,
            })

        legacy_events = (
            MaintenanceEvent.query
            .filter_by(user_id=user_id, motorcycle_id=motorcycle_id)
            .order_by(MaintenanceEvent.date.desc(), MaintenanceEvent.id.desc())
            .all()
        )
        for event in legacy_events:
            entries.append({
                "id": f"event-{event.id}",
                "source": "event",
                "source_id": event.id,
                "date": event.date.isoformat() if event.date else None,
                "mileage": event.mileage,
                "title": "Событие обслуживания",
                "total_cost": event.total_cost or 0,
                "comment": event.comment,
                "works": [{
                    "id": work.id,
                    "component_id": work.component_id,
                    "title": work.title or "Работа",
                    "kind": work.kind,
                    "cost": work.cost or 0,
                    "note": work.note,
                    "date": event.date.isoformat() if event.date else None,
                    "mileage": event.mileage,
                } for work in event.works],
                "created_at": event.created_at.isoformat() if event.created_at else None,
            })

        legacy_maintenances = (
            Maintenance.query
            .filter_by(author_id=user_id, moto_id=motorcycle_id, status="completed")
            .order_by(Maintenance.completed_date.desc(), Maintenance.id.desc())
            .all()
        )
        for item in legacy_maintenances:
            entries.append({
                "id": f"legacy-{item.id}",
                "source": "legacy",
                "source_id": item.id,
                "date": item.completed_date.isoformat() if item.completed_date else None,
                "mileage": item.completed_mileage,
                "title": item.title,
                "total_cost": item.cost or 0,
                "comment": item.description,
                "works": [{
                    "id": item.id,
                    "component_id": None,
                    "title": item.title,
                    "kind": item.category or "other",
                    "cost": item.cost or 0,
                    "note": item.description,
                    "date": item.completed_date.isoformat() if item.completed_date else None,
                    "mileage": item.completed_mileage,
                }],
                "created_at": item.created_at.isoformat() if item.created_at else None,
            })

        entries.sort(key=lambda item: (item["date"] or "", item["created_at"] or ""), reverse=True)
        return entries

    @classmethod
    def list_for_motorcycle(cls, user_id, motorcycle_id, status=None):
        cls._get_motorcycle(user_id, motorcycle_id)
        query = MaintenanceRecord.query.filter_by(
            user_id=user_id, motorcycle_id=motorcycle_id
        )
        if status:
            if status not in MaintenanceRecordStatus.ALL:
                raise ValidationError("Недопустимый статус обслуживания")
            query = query.filter_by(status=status)
        return query.order_by(MaintenanceRecord.created_at.desc(), MaintenanceRecord.id.desc()).all()

    @classmethod
    def get(cls, user_id, record_id):
        return cls._get_record(user_id, record_id)

    @classmethod
    def update(cls, user_id, record_id, payload):
        record = cls._get_record(user_id, record_id)
        if record.status != MaintenanceRecordStatus.PLANNED:
            raise ValidationError("Можно редактировать только запланированное обслуживание")

        if "title" in payload:
            title = (payload["title"] or "").strip()
            if not title:
                raise ValidationError("Название обслуживания обязательно")
            record.title = title
        if "comment" in payload:
            record.comment = payload["comment"]
        if "planned_date" in payload:
            record.planned_date = cls._parse_date(payload["planned_date"], "планирования")
        if "planned_mileage" in payload:
            cls._validate_mileage(payload["planned_mileage"], "Плановый пробег")
            record.planned_mileage = payload["planned_mileage"]

        if "works" in payload:
            items = payload["works"] or []
            if not items:
                raise ValidationError("Обслуживание должно содержать хотя бы одну работу")
            existing = {work.id: work for work in record.works}
            retained_ids = set()
            for item in items:
                work_id = item.get("id")
                if work_id is None:
                    cls._add_work(record, item)
                    continue
                work = existing.get(work_id)
                if work is None:
                    raise ValidationError("Работа не принадлежит этому обслуживанию")
                retained_ids.add(work_id)
                component = cls._resolve_component(record.motorcycle_id, item.get("component_id"))
                title = (item.get("title") or "").strip()
                if not title:
                    raise ValidationError("У каждой работы должно быть название")
                kind = item.get("kind") or MaintenanceWorkKind.OTHER
                if kind not in MaintenanceWorkKind.ALL:
                    raise ValidationError("Недопустимый тип работы")
                mode = item.get("schedule_mode") or MaintenanceScheduleMode.INHERIT
                if mode not in MaintenanceScheduleMode.ALL:
                    raise ValidationError("Недопустимый режим срока")
                work.component_id = component.id if component else None
                work.title = title
                work.category = item.get("category") or "other"
                work.kind = kind
                work.schedule_mode = mode
                work.planned_date = (
                    record.planned_date if mode == MaintenanceScheduleMode.INHERIT
                    else cls._parse_date(item.get("planned_date"), "работы")
                )
                work.planned_mileage = (
                    record.planned_mileage if mode == MaintenanceScheduleMode.INHERIT
                    else item.get("planned_mileage")
                )
                cls._validate_mileage(work.planned_mileage, "Плановый пробег")
                work.repeat_enabled = bool(item.get("repeat_enabled", False))
                work.repeat_interval_km = item.get("repeat_interval_km")
                work.repeat_interval_days = item.get("repeat_interval_days")
                if work.repeat_enabled and not work.repeat_interval_km and not work.repeat_interval_days:
                    raise ValidationError("Для повторения укажите интервал по пробегу или времени")
                work.cost = item.get("cost", 0) or 0
                work.note = item.get("note")
            for work_id, work in existing.items():
                if work_id not in retained_ids:
                    db.session.delete(work)
            record.total_cost = sum(work.cost or 0 for work in record.works)
        else:
            for work in record.works:
                if work.schedule_mode == MaintenanceScheduleMode.INHERIT:
                    work.planned_date = record.planned_date
                    work.planned_mileage = record.planned_mileage

        record.updated_at = datetime.now(timezone.utc)
        db.session.commit()
        return record

    @classmethod
    def complete_work(cls, user_id, record_id, work_id, payload):
        record = cls._get_record(user_id, record_id)
        if record.status == MaintenanceRecordStatus.CANCELLED:
            raise ValidationError("Нельзя выполнять отменённое обслуживание")
        work = next((item for item in record.works if item.id == work_id), None)
        if not work:
            raise NotFoundError("Работа не найдена в этом обслуживании")
        if work.status == MaintenanceWorkStatus.COMPLETED:
            raise ValidationError("Работа уже отмечена выполненной")

        completed_date = cls._parse_date(payload.get("completed_date"), "выполнения")
        completed_mileage = payload.get("completed_mileage")
        cls._validate_mileage(completed_mileage, "Фактический пробег")
        if work.repeat_enabled and work.repeat_interval_days and completed_date is None:
            raise ValidationError("Для повторения по времени укажите фактическую дату")
        if work.repeat_enabled and work.repeat_interval_km and completed_mileage is None:
            raise ValidationError("Для повторения по пробегу укажите фактический пробег")

        cost = payload.get("cost", work.cost)
        if cost is not None and cost < 0:
            raise ValidationError("Стоимость не может быть отрицательной")

        work.completed_date = completed_date
        work.completed_mileage = completed_mileage
        work.cost = cost or 0
        work.status = MaintenanceWorkStatus.COMPLETED
        work.updated_at = datetime.now(timezone.utc)

        moto = cls._get_motorcycle(user_id, record.motorcycle_id)
        if completed_mileage is not None and completed_mileage > (moto.mileage or 0):
            MotorcycleService.set_mileage(moto, completed_mileage)

        cls._sync_component_for_work(work, payload.get("component_sync"))
        record.total_cost = sum(item.cost or 0 for item in record.works)

        if all(item.status == MaintenanceWorkStatus.COMPLETED for item in record.works):
            record.status = MaintenanceRecordStatus.COMPLETED
            dates = [item.completed_date for item in record.works if item.completed_date]
            mileages = [item.completed_mileage for item in record.works]
            record.completed_date = max(dates) if dates else None
            record.completed_mileage = max(mileages) if mileages and all(v is not None for v in mileages) else None
            cls._generate_recurrence(record)
        else:
            record.status = MaintenanceRecordStatus.IN_PROGRESS

        record.updated_at = datetime.now(timezone.utc)
        db.session.commit()
        return record

    @classmethod
    def update_completed_work(cls, user_id, record_id, work_id, payload):
        record = cls._get_record(user_id, record_id)
        if record.status != MaintenanceRecordStatus.COMPLETED:
            raise ValidationError("Редактировать можно только работы завершённого обслуживания")
        work = next((item for item in record.works if item.id == work_id), None)
        if not work or work.status != MaintenanceWorkStatus.COMPLETED:
            raise NotFoundError("Выполненная работа не найдена")

        old_component_id = work.component_id
        component = cls._resolve_component(record.motorcycle_id, payload.get("component_id"))
        title = (payload.get("title") or "").strip()
        if not title:
            raise ValidationError("Название работы обязательно")
        kind = payload.get("kind") or MaintenanceWorkKind.OTHER
        if kind not in MaintenanceWorkKind.ALL:
            raise ValidationError("Недопустимый тип работы")
        completed_date = cls._parse_date(payload.get("completed_date"), "выполнения")
        if completed_date is None:
            raise ValidationError("Укажите фактическую дату выполнения")
        completed_mileage = payload.get("completed_mileage")
        cls._validate_mileage(completed_mileage, "Фактический пробег")
        cost = payload.get("cost", 0)
        if cost is not None and cost < 0:
            raise ValidationError("Стоимость не может быть отрицательной")

        work.component_id = component.id if component else None
        work.title = title
        work.kind = kind
        work.completed_date = completed_date
        work.completed_mileage = completed_mileage
        work.cost = cost or 0
        work.note = payload.get("note")
        work.updated_at = datetime.now(timezone.utc)

        # Keep the automatically generated next operation aligned with edited facts.
        for generated in work.generated_works:
            successor = generated.record
            generated.planned_date = (
                completed_date + timedelta(days=work.repeat_interval_days)
                if work.repeat_enabled and work.repeat_interval_days else None
            )
            generated.planned_mileage = (
                completed_mileage + work.repeat_interval_km
                if work.repeat_enabled and work.repeat_interval_km and completed_mileage is not None else None
            )
            generated.title = work.title
            generated.component_id = work.component_id
            generated.kind = work.kind
            generated.repeat_enabled = work.repeat_enabled
            generated.repeat_interval_km = work.repeat_interval_km
            generated.repeat_interval_days = work.repeat_interval_days
            if successor:
                successor.planned_date = min(
                    (item.planned_date for item in successor.works if item.planned_date is not None),
                    default=None,
                )
                successor.planned_mileage = min(
                    (item.planned_mileage for item in successor.works if item.planned_mileage is not None),
                    default=None,
                )
                successor.updated_at = datetime.now(timezone.utc)

        record.completed_date = max(
            (item.completed_date for item in record.works if item.completed_date is not None),
            default=None,
        )
        mileages = [item.completed_mileage for item in record.works]
        record.completed_mileage = max(mileages) if mileages and all(v is not None for v in mileages) else None
        record.total_cost = sum(item.cost or 0 for item in record.works)
        record.updated_at = datetime.now(timezone.utc)
        affected = {value for value in (old_component_id, work.component_id) if value}
        cls._recalculate_components(affected)
        moto = cls._get_motorcycle(user_id, record.motorcycle_id)
        if record.completed_mileage is not None and record.completed_mileage > (moto.mileage or 0):
            MotorcycleService.set_mileage(moto, record.completed_mileage)
        db.session.commit()
        return record

    @classmethod
    def delete_completed_work(cls, user_id, record_id, work_id):
        record = cls._get_record(user_id, record_id)
        if record.status != MaintenanceRecordStatus.COMPLETED:
            raise ValidationError("Удалять можно только работы завершённого обслуживания")
        work = next((item for item in record.works if item.id == work_id), None)
        if not work or work.status != MaintenanceWorkStatus.COMPLETED:
            raise NotFoundError("Выполненная работа не найдена")

        affected = {item.component_id for item in record.works if item.component_id}
        if len(record.works) == 1:
            attachment_paths = []

            def collect_attachments(current):
                attachment_paths.extend(item.file_path for item in current.attachments)
                for child in current.generated_records:
                    collect_attachments(child)

            collect_attachments(record)
            cls._delete_record_tree(record)
            cls._recalculate_components(affected)
            db.session.commit()
            for file_path in attachment_paths:
                cls._delete_attachment_file(file_path)
            return None
        # Remove the generated follow-up operation as well, so it cannot outlive
        # the completed operation it was created from.
        for generated in list(work.generated_works):
            successor = generated.record
            db.session.delete(generated)
            db.session.flush()
            if successor and not successor.works:
                db.session.delete(successor)
            elif successor:
                successor.planned_date = min(
                    (item.planned_date for item in successor.works if item.planned_date is not None),
                    default=None,
                )
                successor.planned_mileage = min(
                    (item.planned_mileage for item in successor.works if item.planned_mileage is not None),
                    default=None,
                )
                successor.updated_at = datetime.now(timezone.utc)

        db.session.delete(work)
        db.session.flush()
        record.completed_date = max(
            (item.completed_date for item in record.works if item.completed_date is not None),
            default=None,
        )
        mileages = [item.completed_mileage for item in record.works]
        record.completed_mileage = max(mileages) if mileages and all(v is not None for v in mileages) else None
        record.total_cost = sum(item.cost or 0 for item in record.works)
        record.updated_at = datetime.now(timezone.utc)
        cls._recalculate_components(affected)
        db.session.commit()
        return record

    @classmethod
    def _generate_recurrence(cls, source_record):
        repeat_works = [work for work in source_record.works if work.repeat_enabled]
        if not repeat_works:
            return None

        # The whole source record is completed before a successor plan is generated.
        generation = 1
        successor_ids = {
            link.source_work_id
            for link in MaintenanceRecurrenceLink.query.filter(
                MaintenanceRecurrenceLink.source_work_id.in_([w.id for w in repeat_works])
            ).all()
        }
        pending = [work for work in repeat_works if work.id not in successor_ids]
        if not pending:
            return None

        successor = MaintenanceRecord(
            motorcycle_id=source_record.motorcycle_id,
            user_id=source_record.user_id,
            title=source_record.title,
            status=MaintenanceRecordStatus.PLANNED,
            source_record_id=source_record.id,
            comment=source_record.comment,
            total_cost=0,
        )
        db.session.add(successor)
        db.session.flush()

        next_dates = []
        next_mileages = []

        for source_work in pending:
            next_date = (
                source_work.completed_date + timedelta(days=source_work.repeat_interval_days)
                if source_work.repeat_interval_days and source_work.completed_date else None
            )
            next_mileage = (
                source_work.completed_mileage + source_work.repeat_interval_km
                if source_work.repeat_interval_km and source_work.completed_mileage is not None else None
            )
            if next_date is not None:
                next_dates.append(next_date)
            if next_mileage is not None:
                next_mileages.append(next_mileage)

            generated = cls._add_work(
                successor,
                {
                    "component_id": source_work.component_id,
                    "title": source_work.title,
                    "category": source_work.category,
                    "kind": source_work.kind,
                    "schedule_mode": MaintenanceScheduleMode.CUSTOM,
                    "planned_date": next_date.isoformat() if next_date else None,
                    "planned_mileage": next_mileage,
                    "repeat_enabled": source_work.repeat_enabled,
                    "repeat_interval_km": source_work.repeat_interval_km,
                    "repeat_interval_days": source_work.repeat_interval_days,
                    "cost": 0,
                    "note": source_work.note,
                },
                source_work_id=source_work.id,
            )
            db.session.flush()
            db.session.add(MaintenanceRecurrenceLink(
                source_work_id=source_work.id,
                generated_work_id=generated.id,
                generation=generation,
            ))
        # Keep aggregate deadlines on the maintenance record as well as on
        # individual works. The earliest generated deadline represents the
        # next point at which this combined maintenance plan needs attention.
        successor.planned_date = min(next_dates) if next_dates else None
        successor.planned_mileage = min(next_mileages) if next_mileages else None
        successor.total_cost = 0
        return successor

    @classmethod
    def _sync_component_for_work(cls, work, choice):
        if not work.component_id:
            return
        component = db.session.get(MotorcycleComponent, work.component_id)
        if not component:
            return
        should_sync = work.kind == MaintenanceWorkKind.REPLACE
        if work.kind in (MaintenanceWorkKind.ADJUST, MaintenanceWorkKind.REPAIR):
            should_sync = choice == "confirm"
        if not should_sync:
            return
        cls._recalculate_components({component.id})


    @classmethod
    def repeat(cls, user_id, record_id, payload):
        source = cls._get_record(user_id, record_id)
        if source.status != MaintenanceRecordStatus.COMPLETED:
            raise ValidationError("Повторить можно только выполненное обслуживание")

        requested_ids = payload.get("work_ids")
        if requested_ids is None:
            selected = list(source.works)
        else:
            requested_ids = set(requested_ids)
            selected = [work for work in source.works if work.id in requested_ids]
            if len(selected) != len(requested_ids):
                raise ValidationError("Одна или несколько работ не принадлежат этому обслуживанию")
        if not selected:
            raise ValidationError("Выберите хотя бы одну работу для повторения")

        works = [
            {
                "component_id": work.component_id,
                "title": work.title,
                "category": work.category,
                "kind": work.kind,
                "schedule_mode": "inherit",
                "repeat_enabled": work.repeat_enabled,
                "repeat_interval_km": work.repeat_interval_km,
                "repeat_interval_days": work.repeat_interval_days,
                "cost": 0,
                "note": work.note,
            }
            for work in selected
        ]
        return cls.create(user_id, {
            "motorcycle_id": source.motorcycle_id,
            "title": payload.get("title") or source.title,
            "status": "planned",
            "planned_date": payload.get("planned_date"),
            "planned_mileage": payload.get("planned_mileage"),
            "comment": payload.get("comment", source.comment),
            "source_record_id": source.id,
            "works": works,
        })

    @classmethod
    def cancel(cls, user_id, record_id):
        record = cls._get_record(user_id, record_id)
        if record.status == MaintenanceRecordStatus.COMPLETED:
            raise ValidationError("Выполненное обслуживание нельзя отменить")
        if record.status == MaintenanceRecordStatus.CANCELLED:
            return record
        affected = {work.component_id for work in record.works if work.component_id}
        record.status = MaintenanceRecordStatus.CANCELLED
        record.cancelled_at = datetime.now(timezone.utc)
        record.updated_at = datetime.now(timezone.utc)
        cls._recalculate_components(affected)
        db.session.commit()
        return record

    @classmethod
    def _delete_record_tree(cls, record):
        # Generated follow-up plans belong to the source maintenance history.
        # Remove the whole chain when the source record is explicitly deleted.
        for child in list(record.generated_records):
            cls._delete_record_tree(child)
        db.session.delete(record)
        db.session.flush()

    @classmethod
    def delete(cls, user_id, record_id):
        record = cls._get_record(user_id, record_id)
        affected = set()
        attachment_paths = []

        def collect(current):
            affected.update(work.component_id for work in current.works if work.component_id)
            attachment_paths.extend(item.file_path for item in current.attachments)
            for child in current.generated_records:
                collect(child)

        collect(record)
        cls._delete_record_tree(record)
        cls._recalculate_components(affected)
        db.session.commit()
        for file_path in attachment_paths:
            cls._delete_attachment_file(file_path)
    @classmethod
    def _recalculate_components(cls, component_ids):
        for component_id in component_ids:
            component = db.session.get(MotorcycleComponent, component_id)
            if not component:
                continue
            v2_items = (
                db.session.query(MaintenanceRecordWork)
                .join(MaintenanceRecord)
                .filter(
                    MaintenanceRecordWork.component_id == component_id,
                    MaintenanceRecordWork.kind == MaintenanceWorkKind.REPLACE,
                    MaintenanceRecordWork.status == MaintenanceWorkStatus.COMPLETED,
                    MaintenanceRecord.status != MaintenanceRecordStatus.CANCELLED,
                )
                .all()
            )
            legacy_items = (
                db.session.query(LegacyMaintenanceWork)
                .join(MaintenanceEvent)
                .filter(
                    LegacyMaintenanceWork.component_id == component_id,
                    LegacyMaintenanceWork.kind == LegacyWorkKind.REPLACE,
                )
                .all()
            )
            candidates = [
                (work.completed_date, work.id, work.completed_mileage)
                for work in v2_items
            ]
            candidates.extend(
                (work.event.date, work.id, work.event.mileage)
                for work in legacy_items if work.event is not None
            )
            latest = max(
                (item for item in candidates if item[0] is not None),
                key=lambda item: (item[0], item[1]),
                default=None,
            )
            component.last_service_date = latest[0] if latest else None
            component.last_service_mileage = latest[2] if latest else None
