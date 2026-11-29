import random
from datetime import datetime, timedelta, timezone
from flask import current_app
from flask_mail import Mail, Message
from threading import Thread
from app.extensions import db, mail

class EmailService:
    """Сервис для работы с email"""
    
    @staticmethod
    def generate_verification_code() -> str:
        """Генерирует 6-значный код подтверждения"""
        return ''.join(random.choices('0123456789', k=6))

    @staticmethod
    def can_send_email(user, email_type='newsletter'):
        """
        Проверяет, можно ли отправить email пользователю
        email_type: 'newsletter', 'verification', 'notification'
        """
        if not user or not user.email:
            return False

        if not user.email_notifications_enabled:
            return False

        if email_type == 'newsletter' and not user.email_newsletter_enabled:
            return False
        if email_type == 'verification' and not user.email_verification_enabled:
            return False

        return True
    
    @staticmethod
    def send_verification_email(email: str, code: str) -> bool:
        """Отправляет код подтверждения на email"""
        try:
            subject = "Подтверждение регистрации на MotoBind"
            html_body = f"""
            <html>
            <head>
                <style>
                    body {{ font-family: Arial, sans-serif; background: #f5f5f5; padding: 20px; }}
                    .container {{ max-width: 500px; margin: 0 auto; background: white; padding: 30px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }}
                    .header {{ text-align: center; margin-bottom: 20px; }}
                    .header h1 {{ color: #7c3aed; margin: 0; }}
                    .code {{ background: #f0f0ff; padding: 15px; text-align: center; font-size: 32px; font-weight: bold; letter-spacing: 8px; color: #7c3aed; border-radius: 8px; margin: 20px 0; }}
                    .footer {{ text-align: center; color: #888; font-size: 12px; margin-top: 20px; border-top: 1px solid #eee; padding-top: 20px; }}
                    .footer a {{ color: #7c3aed; text-decoration: none; }}
                </style>
            </head>
            <body>
                <div class="container">
                    <div class="header">
                        <h1>🏍️ MotoBind</h1>
                        <p>Добро пожаловать! Подтвердите свою регистрацию</p>
                    </div>
                    <p>Для подтверждения регистрации введите следующий код:</p>
                    <div class="code">{code}</div>
                    <p style="color: #666; font-size: 14px;">Код действителен в течение 15 минут.</p>
                    <p style="color: #999; font-size: 13px;">Если вы не регистрировались на MotoBind, проигнорируйте это письмо.</p>
                    <div class="footer">
                        <p>© 2026 MotoBind. Все права защищены.</p>
                        <p><a href="https://motobind.ru">motobind.ru</a></p>
                    </div>
                </div>
            </body>
            </html>
            """
            
            msg = Message(
                subject=subject,
                recipients=[email],
                html=html_body,
                sender=current_app.config.get('MAIL_DEFAULT_SENDER')
            )
            
            mail.send(msg)
            return True
            
        except Exception as e:
            print(f"Failed to send email: {e}")
            return False
    
    @staticmethod
    def send_password_reset_email(email: str, code: str) -> bool:
        """Отправляет код для сброса пароля"""
        try:
            subject = "Сброс пароля на MotoBind"
            html_body = f"""
            <html>
            <head>
                <style>
                    body {{ font-family: Arial, sans-serif; background: #f5f5f5; padding: 20px; }}
                    .container {{ max-width: 500px; margin: 0 auto; background: white; padding: 30px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }}
                    .header {{ text-align: center; margin-bottom: 20px; }}
                    .header h1 {{ color: #7c3aed; margin: 0; }}
                    .code {{ background: #f0f0ff; padding: 15px; text-align: center; font-size: 32px; font-weight: bold; letter-spacing: 8px; color: #7c3aed; border-radius: 8px; margin: 20px 0; }}
                    .footer {{ text-align: center; color: #888; font-size: 12px; margin-top: 20px; border-top: 1px solid #eee; padding-top: 20px; }}
                </style>
            </head>
            <body>
                <div class="container">
                    <div class="header">
                        <h1>🔐 MotoBind</h1>
                        <p>Запрос на сброс пароля</p>
                    </div>
                    <p>Для сброса пароля введите следующий код:</p>
                    <div class="code">{code}</div>
                    <p style="color: #666; font-size: 14px;">Код действителен в течение 15 минут.</p>
                    <p style="color: #999; font-size: 13px;">Если вы не запрашивали сброс пароля, проигнорируйте это письмо.</p>
                    <div class="footer">
                        <p>© 2026 MotoBind. Все права защищены.</p>
                    </div>
                </div>
            </body>
            </html>
            """
            
            msg = Message(
                subject=subject,
                recipients=[email],
                html=html_body,
                sender=current_app.config.get('MAIL_DEFAULT_SENDER')
            )
            
            mail.send(msg)
            return True
            
        except Exception as e:
            print(f"Failed to send reset email: {e}")
            return False


    @staticmethod
    def start_campaign(app, campaign_id: int, recipients: list[str], subject: str,
                       html_body: str, include_unsubscribe: bool = False) -> None:
        """Запускает отправку писем в отдельном потоке."""
        thread = Thread(
            target=EmailService._send_campaign_thread,
            args=(app, campaign_id, recipients, subject, html_body, include_unsubscribe),
            daemon=True,
        )
        thread.start()

    @staticmethod
    def _send_campaign_thread(app, campaign_id: int, recipients: list[str],
                              subject: str, html_body: str,
                              include_unsubscribe: bool = False) -> None:
        """Отправляет каждое письмо ровно один раз и сохраняет прогресс."""
        from datetime import datetime, timezone
        from itsdangerous import URLSafeTimedSerializer
        from app.models.email_campaign import EmailCampaign

        with app.app_context():
            campaign = db.session.get(EmailCampaign, campaign_id)
            if campaign is None:
                return

            campaign.status = "sending"
            campaign.started_at = datetime.now(timezone.utc)
            db.session.commit()

            serializer = URLSafeTimedSerializer(app.config["SECRET_KEY"])
            failed_emails = []
            sent_count = 0

            try:
                for index, email in enumerate(recipients, start=1):
                    try:
                        final_html = html_body
                        if include_unsubscribe:
                            token = serializer.dumps(email, salt="unsubscribe")
                            unsubscribe_url = (
                                f'{app.config.get("FRONTEND_URL", "").rstrip("/")}'
                                f"/unsubscribe/{token}"
                            )
                            footer = f"""
                            <div style="text-align:center;margin-top:30px;padding-top:20px;border-top:1px solid #eee;">
                                <p style="color:#999;font-size:12px;">
                                    Вы получили это письмо, потому что подписаны на рассылку MotoBind.
                                    <br>
                                    <a href="{unsubscribe_url}" style="color:#7c3aed;text-decoration:underline;">
                                        Отписаться от рассылки
                                    </a>
                                </p>
                            </div>
                            """
                            if "</body>" in final_html.lower():
                                body_index = final_html.lower().rfind("</body>")
                                final_html = final_html[:body_index] + footer + final_html[body_index:]
                            else:
                                final_html += footer

                        message = Message(
                            subject=subject,
                            recipients=[email],
                            html=final_html,
                            sender=app.config.get("MAIL_DEFAULT_SENDER"),
                        )
                        mail.send(message)
                        sent_count += 1
                    except Exception as error:
                        app.logger.exception(
                            "Email campaign %s failed for recipient %s: %s",
                            campaign_id, email, error,
                        )
                        failed_emails.append(email)

                    campaign.sent_count = sent_count
                    campaign.failed_count = len(failed_emails)
                    campaign.failed_emails = list(failed_emails)
                    if index % 10 == 0:
                        db.session.commit()

                campaign.status = (
                    "completed" if not failed_emails
                    else "partial" if sent_count
                    else "failed"
                )
                campaign.completed_at = datetime.now(timezone.utc)
                campaign.sent_count = sent_count
                campaign.failed_count = len(failed_emails)
                campaign.failed_emails = list(failed_emails)
                db.session.commit()
            except Exception:
                db.session.rollback()
                app.logger.exception("Email campaign %s crashed", campaign_id)
                campaign = db.session.get(EmailCampaign, campaign_id)
                if campaign is not None:
                    campaign.status = "failed"
                    campaign.sent_count = sent_count
                    campaign.failed_count = len(failed_emails)
                    campaign.failed_emails = list(failed_emails)
                    campaign.completed_at = datetime.now(timezone.utc)
                    db.session.commit()

    @staticmethod
    def can_send_reminder(user, reminder_type: str) -> bool:
        """
        Проверяет, можно ли отправить reminder-письмо.
        Учитывает глобальный email_* и под-флаги reminders_*.
        """
        if not user or not user.email:
            return False

        if not user.email_notifications_enabled:
            return False

        from app.models.reminder import Reminder
        if reminder_type == Reminder.TYPE_MILEAGE_UPDATE:
            if not user.reminders_mileage_enabled:
                return False
        elif reminder_type in (
            Reminder.TYPE_MAINTENANCE_SOON,
            Reminder.TYPE_MAINTENANCE_OVERDUE,
        ):
            if not user.reminders_maintenance_enabled:
                return False

        return True

    @staticmethod
    def send_reminder_email(user, reminder) -> bool:
        """
        Отправляет email-напоминание пользователю.

        user     — User
        reminder — Reminder

        Возвращает True при успехе, False при любой ошибке.
        Ошибки логирует, не бросает — чтобы cron шёл дальше.
        """
        try:
            moto = reminder.motorcycle
            if not moto:
                print(f"[EmailService] reminder {reminder.id} has no motorcycle")
                return False

            from app.models.reminder import Reminder

            if reminder.type == Reminder.TYPE_MILEAGE_UPDATE:
                subject, html = EmailService._render_mileage_update(user, reminder, moto)
            elif reminder.type == Reminder.TYPE_MAINTENANCE_SOON:
                subject, html = EmailService._render_maintenance_soon(user, reminder, moto)
            elif reminder.type == Reminder.TYPE_MAINTENANCE_OVERDUE:
                subject, html = EmailService._render_maintenance_overdue(user, reminder, moto)
            else:
                print(f"[EmailService] unknown reminder type: {reminder.type}")
                return False

            msg = Message(
                subject=subject,
                recipients=[user.email],
                html=html,
                sender=current_app.config.get('MAIL_DEFAULT_SENDER'),
            )
            mail.send(msg)
            return True

        except Exception as e:
            print(f"[EmailService] Failed to send reminder to {getattr(user, 'email', '?')}: {e}")
            return False

    # ========================================================
    # ШАБЛОНЫ ПИСЕМ (приватные)
    # ========================================================

    @staticmethod
    def _render_mileage_update(user, reminder, moto) -> tuple[str, str]:
        """Письмо: 'обнови пробег'."""
        subject = f"🏍️ Обновите пробег для {moto.name}"

        from datetime import datetime, timezone
        last = moto.mileage_updated_at or moto.updated_at or moto.created_at
        if last is not None and last.tzinfo is None:
            last = last.replace(tzinfo=timezone.utc)
        days = (datetime.now(timezone.utc) - last).days if last else 0

        content = f"""
        <h2 style="color: #0F172A; margin: 0 0 12px;">Привет, {user.username}!</h2>
        <p style="color: #334155; font-size: 15px; line-height: 1.6;">
            Похоже, вы давно не обновляли пробег для <strong>{moto.name}</strong>.
            Последнее обновление было <strong>{days} дн. назад</strong>.
        </p>
        <p style="color: #334155; font-size: 15px; line-height: 1.6;">
            Свежий пробег помогает нам точнее напоминать о предстоящем ТО
            и не пропустить важное обслуживание.
        </p>
        <div style="background: #F0F0FF; padding: 14px 18px; border-radius: 10px; margin: 16px 0;">
            <div style="color: #64748B; font-size: 13px;">Текущий пробег в системе</div>
            <div style="color: #7C3AED; font-size: 22px; font-weight: 700; margin-top: 4px;">
                {moto.mileage or 0} км
            </div>
        </div>
        """

        cta_text = "Обновить пробег"
        cta_url = f"{EmailService._frontend_url()}/garage"

        return subject, EmailService._wrap_email(content, cta_text, cta_url)

    @staticmethod
    def _render_maintenance_soon(user, reminder, moto) -> tuple[str, str]:
        """Письмо о скором ТО по пробегу и/или календарной дате."""
        from datetime import datetime, timezone
        from html import escape
        from zoneinfo import ZoneInfo

        maint = reminder.maintenance
        if not maint:
            return EmailService._render_mileage_update(user, reminder, moto)

        current = moto.mileage or 0
        schedule = []
        triggers = []

        if maint.planned_mileage is not None:
            km_left = maint.planned_mileage - current
            schedule.append(
                f"<div>Плановый пробег: <strong>{maint.planned_mileage} км</strong></div>"
            )
            if 0 < km_left <= 500:
                triggers.append(f"примерно через {km_left} км")

        if maint.planned_date is not None:
            days_left = (maint.planned_date - datetime.now(timezone.utc).astimezone(ZoneInfo("Europe/Moscow")).date()).days
            date_text = maint.planned_date.strftime("%d.%m.%Y")
            schedule.append(f"<div>Плановая дата: <strong>{date_text}</strong></div>")
            if 0 < days_left <= 14:
                triggers.append(f"примерно через {days_left} дн.")

        subject = f"🔧 Скоро ТО: {maint.title}"
        if triggers:
            subject += " — " + " / ".join(triggers)

        schedule_html = "".join(schedule) or "<div>Проверьте план обслуживания.</div>"
        trigger_text = (
            "Ориентир: <strong>" + escape(", ".join(triggers)) + ".</strong>"
            if triggers
            else "Скоро наступит один из запланированных сроков обслуживания."
        )
        content = f"""
        <h2 style="color: #0F172A; margin: 0 0 12px;">Привет, {escape(user.username)}!</h2>
        <p style="color: #334155; font-size: 15px; line-height: 1.6;">
            Для вашего <strong>{escape(moto.name)}</strong> приближается обслуживание:
        </p>
        <div style="background: #FFF7E6; border-left: 4px solid #F59E0B; padding: 14px 18px; border-radius: 8px; margin: 16px 0;">
            <div style="color: #0F172A; font-weight: 600; font-size: 16px;">{escape(maint.title)}</div>
            <div style="color: #64748B; font-size: 13px; margin-top: 6px; line-height: 1.7;">
                {schedule_html}
            </div>
        </div>
        <p style="color: #334155; font-size: 15px; line-height: 1.6;">{trigger_text}</p>
        """

        cta_text = "Перейти к обслуживанию"
        cta_url = f"{EmailService._frontend_url()}/maintenance"
        return subject, EmailService._wrap_email(content, cta_text, cta_url)

    @staticmethod
    def _render_maintenance_overdue(user, reminder, moto) -> tuple[str, str]:
        """Письмо о просроченном ТО по пробегу и/или календарной дате."""
        from datetime import datetime, timezone
        from html import escape
        from zoneinfo import ZoneInfo

        maint = reminder.maintenance
        if not maint:
            return EmailService._render_mileage_update(user, reminder, moto)

        current = moto.mileage or 0
        schedule = []
        overdue_details = []

        if maint.planned_mileage is not None:
            km_delta = maint.planned_mileage - current
            schedule.append(
                f"<div>Плановый пробег: <strong>{maint.planned_mileage} км</strong></div>"
            )
            if km_delta <= 0:
                overdue_details.append(
                    f"по пробегу просрочено на {abs(km_delta)} км"
                )
            else:
                overdue_details.append(
                    f"до планового пробега осталось {km_delta} км"
                )

        if maint.planned_date is not None:
            days_delta = (maint.planned_date - datetime.now(timezone.utc).astimezone(ZoneInfo("Europe/Moscow")).date()).days
            date_text = maint.planned_date.strftime("%d.%m.%Y")
            schedule.append(f"<div>Плановая дата: <strong>{date_text}</strong></div>")
            if days_delta <= 0:
                overdue_details.append(
                    f"срок по дате прошёл {abs(days_delta)} дн. назад"
                )
            else:
                overdue_details.append(
                    f"до плановой даты осталось {days_delta} дн."
                )

        subject = f"⚠️ Просрочено ТО: {maint.title}"
        schedule_html = "".join(schedule) or "<div>Проверьте план обслуживания.</div>"
        details_text = (
            "Условия: <strong>" + escape("; ".join(overdue_details)) + ".</strong>"
            if overdue_details
            else "Плановый срок обслуживания наступил."
        )
        content = f"""
        <h2 style="color: #0F172A; margin: 0 0 12px;">Привет, {escape(user.username)}!</h2>
        <p style="color: #334155; font-size: 15px; line-height: 1.6;">
            Для вашего <strong>{escape(moto.name)}</strong> наступил срок обслуживания:
        </p>
        <div style="background: #FEF2F2; border-left: 4px solid #EF4444; padding: 14px 18px; border-radius: 8px; margin: 16px 0;">
            <div style="color: #0F172A; font-weight: 600; font-size: 16px;">{escape(maint.title)}</div>
            <div style="color: #64748B; font-size: 13px; margin-top: 6px; line-height: 1.7;">
                {schedule_html}
            </div>
        </div>
        <p style="color: #EF4444; font-weight: 600; font-size: 14px;">{details_text}</p>
        <p style="color: #334155; font-size: 15px; line-height: 1.6;">
            Рекомендуем проверить состояние мотоцикла и выполнить обслуживание.
        </p>
        """

        cta_text = "Перейти к обслуживанию"
        cta_url = f"{EmailService._frontend_url()}/maintenance"
        return subject, EmailService._wrap_email(content, cta_text, cta_url)

    # ========================================================
    # ОБЩИЙ КАРКАС ПИСЬМА
    # ========================================================

    @staticmethod
    def _frontend_url() -> str:
        """URL фронта для ссылок в письме."""
        return current_app.config.get('FRONTEND_URL')

    @staticmethod
    def _wrap_email(content_html: str, cta_text: str = None, cta_url: str = None, hint_html: str = None) -> str:
        """
        Оборачивает контент в общий каркас: лого, контейнер, кнопка CTA, футер.
        """
        cta_block = ""
        if cta_text and cta_url:
            cta_block = f"""
            <div style="text-align: center; margin: 24px 0 8px;">
                <a href="{cta_url}"
                   style="display: inline-block; background: #7C3AED; color: #fff;
                          text-decoration: none; padding: 12px 28px; border-radius: 10px;
                          font-weight: 600; font-size: 15px;">
                    {cta_text}
                </a>
            </div>
            """

        hint_block = ""
        if hint_html:
            hint_block = f"""
            <p style="color: #94A3B8; font-size: 13px; text-align: center; margin: 12px 0 0;">
                {hint_html}
            </p>
            """

        return f"""
        <html>
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
        </head>
        <body style="margin: 0; padding: 0; background: #F1F5F9; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Arial, sans-serif;">
            <div style="max-width: 520px; margin: 0 auto; padding: 24px 16px;">
                <div style="text-align: center; margin-bottom: 20px;">
                    <div style="color: #7C3AED; font-size: 22px; font-weight: 700;">🏍️ MotoBind</div>
                </div>
                <div style="background: #FFFFFF; padding: 28px 26px; border-radius: 14px; box-shadow: 0 2px 12px rgba(15,23,42,0.06);">
                    {content_html}
                    {cta_block}
                    {hint_block}
                </div>
                <div style="text-align: center; color: #94A3B8; font-size: 12px; margin-top: 20px; line-height: 1.7;">
                    <p style="margin: 4px 0;">
                        Вы получаете это письмо, потому что включили напоминания в MotoBind.
                    </p>
                    <p style="margin: 4px 0;">
                        Отключить можно в
                        <a href="{EmailService._frontend_url()}/profile"
                           style="color: #7C3AED; text-decoration: underline;">настройках профиля</a>.
                    </p>
                    <p style="margin: 12px 0 0;">© 2026 MotoBind</p>
                </div>
            </div>
        </body>
        </html>
        """