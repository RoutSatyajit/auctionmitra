"""Models package - exports all models for Alembic."""

from app.models.bank import Bank, BankType, Branch
from app.models.base import TimestampMixin, UUIDMixin
from app.models.listing import (
    AssetType,
    Listing,
    ListingContact,
    ListingEvent,
    ListingEventType,
    ListingImage,
    ListingSource,
    ListingStatus,
    PropertyDetails,
    VehicleDetails,
)
from app.models.source import RawDocument, Source, SourceAllowedStatus, SourceType
from app.models.user import (
    AdminReview,
    AdminReviewStatus,
    DeviceToken,
    NotificationChannel,
    NotificationQueue,
    NotificationStatus,
    NotificationType,
    Report,
    ReportReason,
    ReportStatus,
    SavedSearch,
    User,
    UserPlan,
    Watchlist,
)

__all__ = [
    # Base mixins
    "TimestampMixin",
    "UUIDMixin",
    # Source
    "Source",
    "SourceType",
    "SourceAllowedStatus",
    "RawDocument",
    # Bank
    "Bank",
    "BankType",
    "Branch",
    # Listing
    "Listing",
    "ListingStatus",
    "AssetType",
    "ListingSource",
    "ListingContact",
    "VehicleDetails",
    "PropertyDetails",
    "ListingImage",
    "ListingEvent",
    "ListingEventType",
    # User
    "User",
    "UserPlan",
    "SavedSearch",
    "Watchlist",
    "NotificationQueue",
    "NotificationType",
    "NotificationChannel",
    "NotificationStatus",
    "DeviceToken",
    "Report",
    "ReportReason",
    "ReportStatus",
    "AdminReview",
    "AdminReviewStatus",
]