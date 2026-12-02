from app.models.article import Article
from app.models.business_account import BusinessAccount
from app.models.business_client import BusinessClient
from app.models.business_client_vehicle import BusinessClientVehicle
from app.models.course import Course
from app.models.diagnostic_report import DiagnosticReport
from app.models.email_campaign import EmailCampaign
from app.models.lesson import Lesson
from app.models.maintenance import Maintenance
from app.models.maintenance_event import MaintenanceEvent, MaintenanceWork
from app.models.maintenance_v2 import (
    MaintenanceRecord,
    MaintenanceRecordWork,
    MaintenanceTemplate,
    MaintenanceTemplateWork,
    MaintenanceRecurrenceLink,
)
from app.models.manual import Manual, ManualStep
from app.models.motorcycle import Motorcycle
from app.models.motorcycle_component import (
    ComponentCategory,
    ConditionRating,
    MotorcycleComponent,
)
from app.models.notification import Notification
from app.models.post import Post
from app.models.post_comment import PostComment
from app.models.post_like import PostLike
from app.models.post_report import PostReport
from app.models.push_subscription import PushSubscription
from app.models.reminder import Reminder
from app.models.reports import Report
from app.models.service import Service
from app.models.service_booking import ServiceBooking
from app.models.slot_purchase import SlotPurchase
from app.models.slot_adjustment import SlotAdjustment
from app.models.user import User
from app.models.user_course_progress import UserCourseProgress
from app.models.user_course_state import UserCourseState

__all__ = [
    "User",
    "Motorcycle",
    "Maintenance",
    "Manual",
    "ManualStep",
    "Report",
    "Post",
    "PostComment",
    "PostLike",
    "PostReport",
    "PushSubscription",
    "Notification",
    "Reminder",
    "BusinessAccount",
    "BusinessClient",
    "BusinessClientVehicle",
    "Service",
    "ServiceBooking",
    "SlotPurchase",
    "SlotAdjustment",
    "DiagnosticReport",
    "EmailCampaign",
    "Lesson",
    "Course",
    "Article",
    "UserCourseProgress",
    "UserCourseState",
    "MotorcycleComponent",
    "ComponentCategory",
    "ConditionRating",
    "MaintenanceEvent",
    "MaintenanceWork",
    "MaintenanceRecord",
    "MaintenanceRecordWork",
    "MaintenanceTemplate",
    "MaintenanceTemplateWork",
    "MaintenanceRecurrenceLink",
]
