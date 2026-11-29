from datetime import datetime, timezone

from app.extensions import db


class EmailCampaign(db.Model):
    """История отправленных email-рассылок и личных писем."""

    __tablename__ = "email_campaigns"

    id = db.Column(db.Integer, primary_key=True)
    subject = db.Column(db.String(255), nullable=False)
    content = db.Column(db.Text, nullable=False)
    target = db.Column(db.String(32), nullable=False)
    status = db.Column(db.String(20), nullable=False, default="queued")

    created_by_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_by_email = db.Column(db.String(128), nullable=False, default="")

    recipient_emails = db.Column(db.JSON, nullable=False, default=list)
    failed_emails = db.Column(db.JSON, nullable=False, default=list)
    total_count = db.Column(db.Integer, nullable=False, default=0)
    sent_count = db.Column(db.Integer, nullable=False, default=0)
    failed_count = db.Column(db.Integer, nullable=False, default=0)
    skipped_count = db.Column(db.Integer, nullable=False, default=0)

    created_at = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    started_at = db.Column(db.DateTime, nullable=True)
    completed_at = db.Column(db.DateTime, nullable=True)

    def to_dict(self, include_recipients=False, include_content=False):
        data = {
            "id": self.id,
            "subject": self.subject,
            "target": self.target,
            "status": self.status,
            "created_by_id": self.created_by_id,
            "created_by_email": self.created_by_email,
            "total_count": self.total_count,
            "sent_count": self.sent_count,
            "failed_count": self.failed_count,
            "skipped_count": self.skipped_count,
            "failed_emails": self.failed_emails or [],
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
        }
        if include_content:
            data["content"] = self.content
        if include_recipients:
            data["recipient_emails"] = self.recipient_emails or []
        return data
