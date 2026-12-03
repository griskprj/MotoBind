from datetime import datetime, timezone

from app.extensions import db


class MaintenanceRecordStatus:
    PLANNED = "planned"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"

    ALL = (PLANNED, IN_PROGRESS, COMPLETED, CANCELLED)


class MaintenanceWorkStatus:
    PLANNED = "planned"
    COMPLETED = "completed"

    ALL = (PLANNED, COMPLETED)


class MaintenanceWorkKind:
    REPLACE = "replace"
    INSPECT = "inspect"
    ADJUST = "adjust"
    REPAIR = "repair"
    OTHER = "other"

    ALL = (REPLACE, INSPECT, ADJUST, REPAIR, OTHER)


class MaintenanceScheduleMode:
    INHERIT = "inherit"
    CUSTOM = "custom"

    ALL = (INHERIT, CUSTOM)


class MaintenanceRecord(db.Model):
    """Unified maintenance plan or completed maintenance record."""

    __tablename__ = "maintenance_records"

    id = db.Column(db.Integer, primary_key=True)
    motorcycle_id = db.Column(
        db.Integer,
        db.ForeignKey("motorcycles.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False,
        index=True,
    )
    title = db.Column(db.String(120), nullable=False)
    status = db.Column(
        db.String(16), nullable=False, default=MaintenanceRecordStatus.PLANNED,
        index=True,
    )

    planned_date = db.Column(db.Date, nullable=True)
    planned_mileage = db.Column(db.Integer, nullable=True)
    completed_date = db.Column(db.Date, nullable=True)
    completed_mileage = db.Column(db.Integer, nullable=True)

    total_cost = db.Column(db.Integer, nullable=False, default=0)
    comment = db.Column(db.Text, nullable=True)

    source_record_id = db.Column(
        db.Integer,
        db.ForeignKey("maintenance_records.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    template_id = db.Column(
        db.Integer,
        db.ForeignKey("maintenance_templates.id", ondelete="SET NULL"),
        nullable=True,
    )

    created_at = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    updated_at = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )
    cancelled_at = db.Column(db.DateTime, nullable=True)

    motorcycle = db.relationship("Motorcycle")
    user = db.relationship("User")
    source_record = db.relationship(
        "MaintenanceRecord", remote_side=[id], foreign_keys=[source_record_id],
        backref=db.backref("generated_records", lazy="select"),
    )
    template = db.relationship("MaintenanceTemplate", foreign_keys=[template_id])
    works = db.relationship(
        "MaintenanceRecordWork",
        back_populates="record",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="MaintenanceRecordWork.id",
    )

    __table_args__ = (
        db.Index("idx_maintenance_record_motorcycle_status", "motorcycle_id", "status"),
        db.CheckConstraint("total_cost >= 0", name="ck_maintenance_record_total_cost_nonnegative"),
        db.CheckConstraint(
            "planned_mileage IS NULL OR planned_mileage >= 0",
            name="ck_maintenance_record_planned_mileage_nonnegative",
        ),
        db.CheckConstraint(
            "completed_mileage IS NULL OR completed_mileage >= 0",
            name="ck_maintenance_record_completed_mileage_nonnegative",
        ),
    )


class MaintenanceRecordWork(db.Model):
    """A single operation belonging to a unified maintenance record."""

    __tablename__ = "maintenance_record_works"

    id = db.Column(db.Integer, primary_key=True)
    record_id = db.Column(
        db.Integer,
        db.ForeignKey("maintenance_records.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    component_id = db.Column(
        db.Integer,
        db.ForeignKey("motorcycle_components.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    title = db.Column(db.String(120), nullable=False)
    category = db.Column(db.String(32), nullable=False, default="other")
    kind = db.Column(db.String(16), nullable=False, default=MaintenanceWorkKind.OTHER)
    status = db.Column(
        db.String(16), nullable=False, default=MaintenanceWorkStatus.PLANNED,
        index=True,
    )

    schedule_mode = db.Column(
        db.String(16), nullable=False, default=MaintenanceScheduleMode.INHERIT
    )
    planned_date = db.Column(db.Date, nullable=True)
    planned_mileage = db.Column(db.Integer, nullable=True)
    completed_date = db.Column(db.Date, nullable=True)
    completed_mileage = db.Column(db.Integer, nullable=True)

    repeat_enabled = db.Column(db.Boolean, nullable=False, default=False)
    repeat_interval_km = db.Column(db.Integer, nullable=True)
    repeat_interval_days = db.Column(db.Integer, nullable=True)

    cost = db.Column(db.Integer, nullable=False, default=0)
    note = db.Column(db.Text, nullable=True)

    source_work_id = db.Column(
        db.Integer,
        db.ForeignKey("maintenance_record_works.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    created_at = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    updated_at = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    record = db.relationship("MaintenanceRecord", back_populates="works")
    component = db.relationship("MotorcycleComponent")
    source_work = db.relationship(
        "MaintenanceRecordWork", remote_side=[id], foreign_keys=[source_work_id],
        backref=db.backref("generated_works", lazy="select"),
    )

    __table_args__ = (
        db.CheckConstraint("cost >= 0", name="ck_maintenance_record_work_cost_nonnegative"),
        db.CheckConstraint(
            "planned_mileage IS NULL OR planned_mileage >= 0",
            name="ck_maintenance_record_work_planned_mileage_nonnegative",
        ),
        db.CheckConstraint(
            "completed_mileage IS NULL OR completed_mileage >= 0",
            name="ck_maintenance_record_work_completed_mileage_nonnegative",
        ),
        db.CheckConstraint(
            "repeat_interval_km IS NULL OR repeat_interval_km > 0",
            name="ck_maintenance_record_work_repeat_km_positive",
        ),
        db.CheckConstraint(
            "repeat_interval_days IS NULL OR repeat_interval_days > 0",
            name="ck_maintenance_record_work_repeat_days_positive",
        ),
    )


class MaintenanceTemplate(db.Model):
    """User-owned template; motorcycle_id NULL means account-wide template."""

    __tablename__ = "maintenance_templates"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    motorcycle_id = db.Column(
        db.Integer, db.ForeignKey("motorcycles.id", ondelete="CASCADE"),
        nullable=True, index=True,
    )
    title = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text, nullable=True)
    created_at = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    updated_at = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    user = db.relationship("User")
    motorcycle = db.relationship("Motorcycle")
    works = db.relationship(
        "MaintenanceTemplateWork",
        back_populates="template",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="MaintenanceTemplateWork.sort_order",
    )


class MaintenanceTemplateWork(db.Model):
    """Work definition inside a reusable maintenance template."""

    __tablename__ = "maintenance_template_works"

    id = db.Column(db.Integer, primary_key=True)
    template_id = db.Column(
        db.Integer,
        db.ForeignKey("maintenance_templates.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    component_id = db.Column(
        db.Integer,
        db.ForeignKey("motorcycle_components.id", ondelete="SET NULL"),
        nullable=True,
    )
    component_template_key = db.Column(db.String(40), nullable=True)
    title = db.Column(db.String(120), nullable=False)
    category = db.Column(db.String(32), nullable=False, default="other")
    kind = db.Column(db.String(16), nullable=False, default=MaintenanceWorkKind.OTHER)
    sort_order = db.Column(db.Integer, nullable=False, default=0)

    template = db.relationship("MaintenanceTemplate", back_populates="works")
    component = db.relationship("MotorcycleComponent")


class MaintenanceRecurrenceLink(db.Model):
    """Idempotency ledger connecting a completed work to its generated successor."""

    __tablename__ = "maintenance_recurrence_links"

    id = db.Column(db.Integer, primary_key=True)
    source_work_id = db.Column(
        db.Integer,
        db.ForeignKey("maintenance_record_works.id", ondelete="CASCADE"),
        nullable=False,
    )
    generated_work_id = db.Column(
        db.Integer,
        db.ForeignKey("maintenance_record_works.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    generation = db.Column(db.Integer, nullable=False, default=1)
    created_at = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    source_work = db.relationship(
        "MaintenanceRecordWork", foreign_keys=[source_work_id]
    )
    generated_work = db.relationship(
        "MaintenanceRecordWork", foreign_keys=[generated_work_id]
    )

    __table_args__ = (
        db.UniqueConstraint(
            "source_work_id", "generation",
            name="uq_maintenance_recurrence_source_generation",
        ),
    )


class MaintenanceRecordAttachment(db.Model):
    """Private file attached to a user's maintenance record."""

    __tablename__ = "maintenance_record_attachments"

    id = db.Column(db.Integer, primary_key=True)
    record_id = db.Column(db.Integer, db.ForeignKey("maintenance_records.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    file_name = db.Column(db.String(255), nullable=False)
    file_path = db.Column(db.String(500), nullable=False)
    mime_type = db.Column(db.String(100), nullable=False)
    file_size = db.Column(db.Integer, nullable=False, default=0)
    created_at = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))

    record = db.relationship("MaintenanceRecord", backref=db.backref("attachments", cascade="all, delete-orphan", passive_deletes=True, order_by="MaintenanceRecordAttachment.created_at"))
    user = db.relationship("User")
