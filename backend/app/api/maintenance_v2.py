from flask import Blueprint, jsonify, request, current_app, send_from_directory
from flask_jwt_extended import jwt_required

from app.schemas.maintenance_v2 import (
    MaintenanceRecordCreate,
    MaintenanceRecordUpdate,
    MaintenanceRecordRepeat,
    MaintenanceWorkCompletion,
    MaintenanceCompletedWorkUpdate,
)
from app.services.maintenance_v2_service import MaintenanceV2Service
from app.utils.helpers import get_current_user_id

maintenance_v2 = Blueprint("maintenance_v2", __name__)


@maintenance_v2.route("/motorcycle/<int:motorcycle_id>/history", methods=["GET"])
@jwt_required()
def motorcycle_history(motorcycle_id):
    entries = MaintenanceV2Service.history_for_motorcycle(
        user_id=get_current_user_id(),
        motorcycle_id=motorcycle_id,
    )
    return jsonify({"items": entries, "total": len(entries)}), 200


@maintenance_v2.route("/motorcycle/<int:motorcycle_id>", methods=["GET"])
@jwt_required()
def list_records(motorcycle_id):
    records = MaintenanceV2Service.list_for_motorcycle(
        user_id=get_current_user_id(),
        motorcycle_id=motorcycle_id,
        status=request.args.get("status"),
    )
    return jsonify([MaintenanceV2Service.serialize(record) for record in records]), 200


@maintenance_v2.route("/", methods=["POST"])
@jwt_required()
def create_record():
    data = MaintenanceRecordCreate.model_validate(request.get_json(silent=True) or {})
    record = MaintenanceV2Service.create(
        user_id=get_current_user_id(),
        payload=data.model_dump(),
    )
    return jsonify(MaintenanceV2Service.serialize(record)), 201


@maintenance_v2.route("/<int:record_id>", methods=["GET"])
@jwt_required()
def get_record(record_id):
    record = MaintenanceV2Service.get(get_current_user_id(), record_id)
    return jsonify(MaintenanceV2Service.serialize(record)), 200


@maintenance_v2.route("/<int:record_id>", methods=["PUT"])
@jwt_required()
def update_record(record_id):
    data = MaintenanceRecordUpdate.model_validate(request.get_json(silent=True) or {})
    record = MaintenanceV2Service.update(
        user_id=get_current_user_id(),
        record_id=record_id,
        payload=data.updates(),
    )
    return jsonify(MaintenanceV2Service.serialize(record)), 200


@maintenance_v2.route("/<int:record_id>/works/<int:work_id>", methods=["PUT"])
@jwt_required()
def update_completed_work(record_id, work_id):
    data = MaintenanceCompletedWorkUpdate.model_validate(request.get_json(silent=True) or {})
    record = MaintenanceV2Service.update_completed_work(
        user_id=get_current_user_id(),
        record_id=record_id,
        work_id=work_id,
        payload=data.model_dump(),
    )
    return jsonify(MaintenanceV2Service.serialize(record)), 200


@maintenance_v2.route("/<int:record_id>/works/<int:work_id>", methods=["DELETE"])
@jwt_required()
def delete_completed_work(record_id, work_id):
    record = MaintenanceV2Service.delete_completed_work(
        user_id=get_current_user_id(),
        record_id=record_id,
        work_id=work_id,
    )
    if record is None:
        return jsonify({"message": "Последняя работа и обслуживание удалены", "record_deleted": True}), 200
    return jsonify(MaintenanceV2Service.serialize(record)), 200


@maintenance_v2.route("/<int:record_id>/works/<int:work_id>/complete", methods=["POST"])
@jwt_required()
def complete_work(record_id, work_id):
    data = MaintenanceWorkCompletion.model_validate(request.get_json(silent=True) or {})
    record = MaintenanceV2Service.complete_work(
        user_id=get_current_user_id(),
        record_id=record_id,
        work_id=work_id,
        payload=data.model_dump(),
    )
    return jsonify(MaintenanceV2Service.serialize(record)), 200



@maintenance_v2.route("/<int:record_id>/repeat", methods=["POST"])
@jwt_required()
def repeat_record(record_id):
    data = MaintenanceRecordRepeat.model_validate(request.get_json(silent=True) or {})
    record = MaintenanceV2Service.repeat(
        user_id=get_current_user_id(),
        record_id=record_id,
        payload=data.model_dump(),
    )
    return jsonify(MaintenanceV2Service.serialize(record)), 201

@maintenance_v2.route("/<int:record_id>/cancel", methods=["POST"])
@jwt_required()
def cancel_record(record_id):
    record = MaintenanceV2Service.cancel(get_current_user_id(), record_id)
    return jsonify(MaintenanceV2Service.serialize(record)), 200


@maintenance_v2.route("/<int:record_id>", methods=["DELETE"])
@jwt_required()
def delete_record(record_id):
    MaintenanceV2Service.delete(get_current_user_id(), record_id)
    return jsonify({"message": "Обслуживание окончательно удалено"}), 200


@maintenance_v2.route("/<int:record_id>/attachments", methods=["GET"])
@jwt_required()
def list_attachments(record_id):
    items = MaintenanceV2Service.list_attachments(get_current_user_id(), record_id)
    return jsonify(items), 200


@maintenance_v2.route("/<int:record_id>/attachments", methods=["POST"])
@jwt_required()
def upload_attachment(record_id):
    uploaded = request.files.get("file")
    item = MaintenanceV2Service.add_attachment(get_current_user_id(), record_id, uploaded)
    return jsonify(item), 201


@maintenance_v2.route("/<int:record_id>/attachments/<int:attachment_id>/file", methods=["GET"])
@jwt_required()
def download_attachment(record_id, attachment_id):
    attachment = MaintenanceV2Service.get_attachment_file(get_current_user_id(), record_id, attachment_id)
    return send_from_directory(
        current_app.config["UPLOAD_FOLDER"], attachment.file_path,
        as_attachment=attachment.mime_type == "application/pdf",
        download_name=attachment.file_name,
        mimetype=attachment.mime_type,
    )


@maintenance_v2.route("/<int:record_id>/attachments/<int:attachment_id>", methods=["DELETE"])
@jwt_required()
def delete_attachment(record_id, attachment_id):
    MaintenanceV2Service.delete_attachment(get_current_user_id(), record_id, attachment_id)
    return jsonify({"message": "Вложение удалено"}), 200
