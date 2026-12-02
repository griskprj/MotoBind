from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required

from app.schemas.maintenance_template import (
    MaintenanceTemplateApply,
    MaintenanceTemplateCreate,
    MaintenanceTemplateUpdate,
)
from app.services.maintenance_template_service import MaintenanceTemplateService
from app.services.maintenance_v2_service import MaintenanceV2Service
from app.utils.helpers import get_current_user_id

maintenance_templates = Blueprint("maintenance_templates", __name__)


@maintenance_templates.route("/", methods=["GET"])
@jwt_required()
def list_templates():
    motorcycle_id = request.args.get("motorcycle_id", type=int)
    items = MaintenanceTemplateService.list_for_user(get_current_user_id(), motorcycle_id)
    return jsonify([MaintenanceTemplateService.serialize(item) for item in items]), 200


@maintenance_templates.route("/", methods=["POST"])
@jwt_required()
def create_template():
    data = MaintenanceTemplateCreate.model_validate(request.get_json(silent=True) or {})
    item = MaintenanceTemplateService.create(get_current_user_id(), data.model_dump())
    return jsonify(MaintenanceTemplateService.serialize(item)), 201


@maintenance_templates.route("/<int:template_id>", methods=["GET"])
@jwt_required()
def get_template(template_id):
    item = MaintenanceTemplateService._get(get_current_user_id(), template_id)
    return jsonify(MaintenanceTemplateService.serialize(item)), 200


@maintenance_templates.route("/<int:template_id>", methods=["PUT"])
@jwt_required()
def update_template(template_id):
    data = MaintenanceTemplateUpdate.model_validate(request.get_json(silent=True) or {})
    item = MaintenanceTemplateService.update(
        get_current_user_id(), template_id, data.updates()
    )
    return jsonify(MaintenanceTemplateService.serialize(item)), 200


@maintenance_templates.route("/<int:template_id>", methods=["DELETE"])
@jwt_required()
def delete_template(template_id):
    MaintenanceTemplateService.delete(get_current_user_id(), template_id)
    return jsonify({"message": "Шаблон удалён. Созданные из него обслуживания сохранены."}), 200


@maintenance_templates.route("/<int:template_id>/apply", methods=["POST"])
@jwt_required()
def apply_template(template_id):
    data = MaintenanceTemplateApply.model_validate(request.get_json(silent=True) or {})
    record = MaintenanceTemplateService.apply(
        user_id=get_current_user_id(),
        template_id=template_id,
        motorcycle_id=data.motorcycle_id,
        planned_date=data.planned_date,
        planned_mileage=data.planned_mileage,
        title=data.title,
        comment=data.comment,
    )
    return jsonify(MaintenanceV2Service.serialize(record)), 201
