import os

from app.exceptions import register_error_handlers
from app.extensions import cors, db, jwt, mail, migrate, swagger, limiter
from app.scheduler import start_scheduler
from config import settings
from flask import Flask, jsonify, send_from_directory

__version__ = "1.12.0"


def create_app(config_override=None):
    app = Flask(__name__)

    app.config.from_mapping(
        SECRET_KEY=settings.SECRET_KEY,
        DEBUG=settings.DEBUG,
        SQLALCHEMY_DATABASE_URI=settings.DATABASE_URL,
        SQLALCHEMY_TRACK_MODIFICATIONS=settings.SQLALCHEMY_TRACK_MODIFICATIONS,
        JWT_SECRET_KEY=settings.JWT_SECRET_KEY,
        JWT_ACCESS_TOKEN_EXPIRES=settings.JWT_ACCESS_TOKEN_EXPIRES,
        JWT_REFRESH_TOKEN_EXPIRES=settings.JWT_REFRESH_TOKEN_EXPIRES,
        UPLOAD_FOLDER=settings.UPLOAD_FOLDER,
        MAX_CONTENT_LENGTH=settings.MAX_CONTENT_LENGTH,
        CORS_ORIGINS=settings.get_cors_origins(),
        MAIL_SERVER=settings.MAIL_SERVER,
        MAIL_PORT=settings.MAIL_PORT,
        MAIL_USE_SSL=settings.MAIL_USE_SSL,
        MAIL_USE_TLS=settings.MAIL_USE_TLS,
        MAIL_USERNAME=settings.MAIL_USERNAME,
        MAIL_PASSWORD=settings.MAIL_PASSWORD,
        MAIL_DEFAULT_SENDER=settings.MAIL_DEFAULT_SENDER,
        FRONTEND_URL=settings.FRONTEND_URL,
        CRON_SECRET=settings.CRON_SECRET,
        ENABLE_DEV_SCHEDULER=settings.ENABLE_DEV_SCHEDULER,
        DISABLE_SCHEDULER=settings.DISABLE_SCHEDULER,
        ROBOKASSA_MERCHANT_LOGIN=settings.ROBOKASSA_MERCHANT_LOGIN,
        ROBOKASSA_PASSWORD_1=settings.ROBOKASSA_PASSWORD_1,
        ROBOKASSA_PASSWORD_2=settings.ROBOKASSA_PASSWORD_2,
        ROBOKASSA_TEST_PASSWORD_1=settings.ROBOKASSA_TEST_PASSWORD_1,
        ROBOKASSA_TEST_PASSWORD_2=settings.ROBOKASSA_TEST_PASSWORD_2,
        ROBOKASSA_HASH_ALGORITHM=settings.ROBOKASSA_HASH_ALGORITHM,
        ROBOKASSA_TEST_MODE=settings.ROBOKASSA_TEST_MODE,
        ROBOKASSA_PAYMENT_OBJECT=settings.ROBOKASSA_PAYMENT_OBJECT,
        ROBOKASSA_TAX=settings.ROBOKASSA_TAX,
        ROBOKASSA_PAYMENT_METHOD=settings.ROBOKASSA_PAYMENT_METHOD,
        WEBPUSH_VAPID_PUBLIC_KEY=settings.WEBPUSH_VAPID_PUBLIC_KEY,
        WEBPUSH_VAPID_PRIVATE_KEY=settings.WEBPUSH_VAPID_PRIVATE_KEY,
        WEBPUSH_VAPID_SUBJECT=settings.WEBPUSH_VAPID_SUBJECT,
    )

    if config_override:
        app.config.update(config_override)

    cors.init_app(
        app,
        resources={r"/api/*": {"origins": settings.get_cors_origins()}},
        supports_credentials=True,
    )
    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    limiter.init_app(app)
    swagger.init_app(app)
    mail.init_app(app)
    register_error_handlers(app)

    if not app.config.get("TESTING"):
        start_scheduler(app)

    @app.route("/uploads/<path:filename>")
    def serve_uploaded_file(filename):
        """Сервит загруженные файлы"""
        try:
            upload_folder = os.path.abspath(app.config["UPLOAD_FOLDER"])
            file_path = os.path.join(upload_folder, filename)

            if not os.path.exists(file_path):
                for root, dirs, files in os.walk(upload_folder):
                    if os.path.basename(filename) in files:
                        rel_path = os.path.relpath(
                            os.path.join(root, os.path.basename(filename)),
                            upload_folder,
                        )
                        return send_from_directory(upload_folder, rel_path)

                app.logger.error(f"File not found: {file_path}")
                return jsonify({"error": "File not found"}), 404

            return send_from_directory(upload_folder, filename)

        except Exception as e:
            app.logger.error(f"Error serving file: {e}")
            return jsonify({"error": str(e)}), 500

    @app.route("/api/uploads/<path:filename>")
    def serve_uploaded_file_api(filename):
        """Сервит загруженные файлы через /api"""
        return serve_uploaded_file(filename)

    @app.route("/api/version")
    def version():
        return jsonify({"version": __version__})

    @app.errorhandler(429)
    def ratelimit_handler(e):
        return jsonify(error="Слишком много запросов. Попробуйте позже."), 429

    from app.api.admin import admin
    from app.api.auth import auth
    from app.api.booking import booking
    from app.api.business import business
    from app.api.components import components
    from app.api.diagnostics import diagnostics
    from app.api.learning import learning
    from app.api.learning_admin import learning_admin
    from app.api.maintenance import maintenance
    from app.api.maintenance_event import maintenance_events
    from app.api.maintenance_v2 import maintenance_v2
    from app.api.maintenance_templates import maintenance_templates
    from app.api.manuals import manual
    from app.api.motorcycle import motorcycle
    from app.api.payments import payments
    from app.api.notifications import notifications_bp
    from app.api.reminders import reminders_bp
    from app.api.services import services
    from app.api.social import social_bp
    from app.api.statistic import statistic
    from app.api.user import user

    app.register_blueprint(auth, url_prefix="/api/auth")
    app.register_blueprint(motorcycle, url_prefix="/api/motorcycle")
    app.register_blueprint(payments, url_prefix="/api/payments")
    app.register_blueprint(statistic, url_prefix="/api/statistic")
    app.register_blueprint(maintenance, url_prefix="/api/maintenance")
    app.register_blueprint(maintenance_v2, url_prefix="/api/v2/maintenance-records")
    app.register_blueprint(maintenance_templates, url_prefix="/api/v2/maintenance-templates")
    app.register_blueprint(manual, url_prefix="/api/manual")
    app.register_blueprint(admin, url_prefix="/api/admin")
    app.register_blueprint(user, url_prefix="/api/user")
    app.register_blueprint(notifications_bp, url_prefix="/api/notifications")
    app.register_blueprint(social_bp, url_prefix="/api/social")
    app.register_blueprint(reminders_bp, url_prefix="/api/reminders")
    app.register_blueprint(business, url_prefix="/api/business")
    app.register_blueprint(services, url_prefix="/api/services")
    app.register_blueprint(booking, url_prefix="/api/bookings")
    app.register_blueprint(diagnostics, url_prefix="/api/diagnostics")
    app.register_blueprint(learning, url_prefix="/api/learning")
    app.register_blueprint(learning_admin, url_prefix="/api/learning/admin")
    app.register_blueprint(
        components, url_prefix="/api/motorcycle/<int:moto_id>/components"
    )
    app.register_blueprint(maintenance_events, url_prefix="/api/maintenance/events")

    # Таблицы, добавленные после первоначального внедрения миграций,
    # создаются идемпотентно при запуске приложения.
    from app.models.email_campaign import EmailCampaign
    from app.models.maintenance_v2 import (
        MaintenanceTemplate,
        MaintenanceRecord,
        MaintenanceTemplateWork,
        MaintenanceRecordWork,
        MaintenanceRecurrenceLink,
        MaintenanceRecordAttachment,
    )

    with app.app_context():
        EmailCampaign.__table__.create(bind=db.engine, checkfirst=True)
        # Соблюдаем порядок внешних ключей. Старые таблицы не изменяются.
        for model in (
            MaintenanceTemplate,
            MaintenanceRecord,
            MaintenanceTemplateWork,
            MaintenanceRecordWork,
            MaintenanceRecurrenceLink,
            MaintenanceRecordAttachment,
        ):
            model.__table__.create(bind=db.engine, checkfirst=True)

    return app
