from sqlalchemy import or_
from app.exceptions import ForbiddenError, NotFoundError, ValidationError
from app.extensions import db
from app.models.maintenance_v2 import MaintenanceTemplate, MaintenanceTemplateWork
from app.models.motorcycle_component import MotorcycleComponent
from app.services.maintenance_v2_service import MaintenanceV2Service


class MaintenanceTemplateService:
    @staticmethod
    def _get(user_id, template_id):
        template = db.session.get(MaintenanceTemplate, template_id)
        if not template:
            raise NotFoundError("Шаблон обслуживания не найден")
        if template.user_id != user_id:
            raise ForbiddenError("Нет доступа к этому шаблону")
        return template

    @staticmethod
    def serialize(template):
        return {
            "id": template.id,
            "user_id": template.user_id,
            "motorcycle_id": template.motorcycle_id,
            "title": template.title,
            "description": template.description,
            "created_at": template.created_at.isoformat() if template.created_at else None,
            "updated_at": template.updated_at.isoformat() if template.updated_at else None,
            "works": [
                {
                    "id": work.id,
                    "component_id": work.component_id,
                    "component_template_key": work.component_template_key,
                    "title": work.title,
                    "category": work.category,
                    "kind": work.kind,
                    "sort_order": work.sort_order,
                }
                for work in template.works
            ],
        }

    @classmethod
    def list_for_user(cls, user_id, motorcycle_id=None):
        if motorcycle_id is not None:
            MaintenanceV2Service._get_motorcycle(user_id, motorcycle_id)
        query = MaintenanceTemplate.query.filter_by(user_id=user_id)
        if motorcycle_id is not None:
            query = query.filter(
                or_(
                    MaintenanceTemplate.motorcycle_id.is_(None),
                    MaintenanceTemplate.motorcycle_id == motorcycle_id,
                )
            )
        return query.order_by(MaintenanceTemplate.title.asc()).all()

    @classmethod
    def create(cls, user_id, payload):
        motorcycle_id = payload.get("motorcycle_id")
        if motorcycle_id is not None:
            MaintenanceV2Service._get_motorcycle(user_id, motorcycle_id)
        works = payload.get("works") or []
        if not works:
            raise ValidationError("Шаблон должен содержать хотя бы одну работу")

        template = MaintenanceTemplate(
            user_id=user_id,
            motorcycle_id=motorcycle_id,
            title=(payload.get("title") or "").strip(),
            description=payload.get("description"),
        )
        if not template.title:
            raise ValidationError("Название шаблона обязательно")
        db.session.add(template)
        db.session.flush()

        for index, item in enumerate(works):
            cls._add_template_work(template, item, index)
        db.session.commit()
        return template

    @staticmethod
    def _add_template_work(template, item, index):
        title = (item.get("title") or "").strip()
        if not title:
            raise ValidationError("У каждой работы шаблона должно быть название")
        kind = item.get("kind") or "other"
        if kind not in ("replace", "inspect", "adjust", "repair", "other"):
            raise ValidationError("Недопустимый тип работы")
        component_id = item.get("component_id")
        component_key = item.get("component_template_key")
        if template.motorcycle_id is None and component_id is not None:
            raise ValidationError("Глобальный шаблон не может ссылаться на компонент конкретного мотоцикла")
        if component_id is not None:
            component = db.session.get(MotorcycleComponent, component_id)
            if not component or component.motorcycle_id != template.motorcycle_id:
                raise ValidationError("Компонент не принадлежит мотоциклу шаблона")
        db.session.add(MaintenanceTemplateWork(
            template_id=template.id,
            component_id=component_id,
            component_template_key=component_key,
            title=title,
            category=item.get("category") or "other",
            kind=kind,
            sort_order=item.get("sort_order", index),
        ))

    @classmethod
    def update(cls, user_id, template_id, payload):
        template = cls._get(user_id, template_id)
        if "title" in payload:
            title = (payload["title"] or "").strip()
            if not title:
                raise ValidationError("Название шаблона обязательно")
            template.title = title
        if "description" in payload:
            template.description = payload["description"]
        if "works" in payload:
            works = payload["works"] or []
            if not works:
                raise ValidationError("Шаблон должен содержать хотя бы одну работу")
            for work in list(template.works):
                db.session.delete(work)
            db.session.flush()
            for index, item in enumerate(works):
                cls._add_template_work(template, item, index)
        db.session.commit()
        return template

    @classmethod
    def delete(cls, user_id, template_id):
        template = cls._get(user_id, template_id)
        db.session.delete(template)
        db.session.commit()

    @classmethod
    def apply(cls, user_id, template_id, motorcycle_id, planned_date=None, planned_mileage=None, title=None, comment=None):
        template = cls._get(user_id, template_id)
        MaintenanceV2Service._get_motorcycle(user_id, motorcycle_id)
        if template.motorcycle_id is not None and template.motorcycle_id != motorcycle_id:
            raise ValidationError("Этот шаблон предназначен для другого мотоцикла")

        works = []
        for item in template.works:
            component_id = item.component_id
            if template.motorcycle_id is None and item.component_template_key:
                component = MotorcycleComponent.query.filter_by(
                    motorcycle_id=motorcycle_id,
                    template_key=item.component_template_key,
                    is_active=True,
                ).first()
                component_id = component.id if component else None
            works.append({
                "component_id": component_id,
                "title": item.title,
                "category": item.category,
                "kind": item.kind,
                "schedule_mode": "inherit",
                "repeat_enabled": False,
                "cost": 0,
            })

        return MaintenanceV2Service.create(user_id, {
            "motorcycle_id": motorcycle_id,
            "title": title or template.title,
            "status": "planned",
            "planned_date": planned_date,
            "planned_mileage": planned_mileage,
            "comment": comment,
            "template_id": template.id,
            "works": works,
        })
