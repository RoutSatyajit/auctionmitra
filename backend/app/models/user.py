"""User and alert models."""

import enum
import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import (
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.models.base import TimestampMixin, UUIDMixin


class UserPlan(str, enum.Enum):
    """User subscription plan."""

    FREE = "free"
    PREMIUM = "premium"


class User(Base, UUIDMixin, TimestampMixin):
    """App users (minimum data)."""

    __tablename__ = "users"

    auth_id: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    language: Mapped[str] = mapped_column(String(10), default="en", nullable=False)
    city: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    plan: Mapped[UserPlan] = mapped_column(
        Enum(UserPlan, native_enum=False),
        default=UserPlan.FREE,
        nullable=False,
    )

    saved_searches: Mapped[list["SavedSearch"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )
    watchlist: Mapped[list["Watchlist"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )
    device_tokens: Mapped[list["DeviceToken"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )
    notification_queue: Mapped[list["NotificationQueue"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )
    reports: Mapped[list["Report"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        Index("ix_users_auth_id", "auth_id"),
        Index("ix_users_email", "email"),
    )


class SavedSearch(Base, UUIDMixin, TimestampMixin):
    """User alerts - saved searches with filters."""

    __tablename__ = "saved_searches"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    filters: Mapped[dict] = mapped_column(JSONB, nullable=False, default={})
    radius_km: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    frequency: Mapped[str] = mapped_column(
        String(20), default="daily", nullable=False
    )  # instant, daily
    channels: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False, default=["push"]
    )  # push, telegram, email
    active: Mapped[bool] = mapped_column(default=True, nullable=False)

    user: Mapped["User"] = relationship(back_populates="saved_searches")

    __table_args__ = (
        Index("ix_saved_searches_user_id", "user_id"),
        Index("ix_saved_searches_active", "active"),
    )


class Watchlist(Base, UUIDMixin, TimestampMixin):
    """Saved auctions for deadline reminders."""

    __tablename__ = "watchlist"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    listing_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("listings.id", ondelete="CASCADE"),
        nullable=False,
    )

    user: Mapped["User"] = relationship(back_populates="watchlist")
    listing: Mapped["Listing"] = relationship()

    __table_args__ = (
        UniqueConstraint(
            "user_id", "listing_id", name="uq_watchlist_user_listing"
        ),
        Index("ix_watchlist_user_id", "user_id"),
        Index("ix_watchlist_listing_id", "listing_id"),
    )


class NotificationType(str, enum.Enum):
    """Type of notification."""

    NEW_MATCH = "new_match"
    PRICE_DROP = "price_drop"
    RELISTED_LOWER = "relisted_lower"
    INSPECTION_REMINDER = "inspection_reminder"
    EMD_DEADLINE_REMINDER = "emd_deadline_reminder"
    AUCTION_DAY_REMINDER = "auction_day_reminder"
    AUCTION_HOUR_REMINDER = "auction_hour_reminder"
    CANCELLED = "cancelled"
    POSTPONED = "postponed"
    DATE_CHANGED = "date_changed"


class NotificationChannel(str, enum.Enum):
    """Notification delivery channel."""

    PUSH = "push"
    TELEGRAM = "telegram"
    EMAIL = "email"
    WHATSAPP = "whatsapp"


class NotificationStatus(str, enum.Enum):
    """Notification delivery status."""

    PENDING = "pending"
    SENT = "sent"
    DELIVERED = "delivered"
    OPENED = "opened"
    CLICKED = "clicked"
    FAILED = "failed"


class NotificationQueue(Base, UUIDMixin, TimestampMixin):
    """Outgoing alerts queue."""

    __tablename__ = "notification_queue"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    listing_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("listings.id", ondelete="SET NULL"),
        nullable=True,
    )
    type: Mapped[NotificationType] = mapped_column(
        Enum(NotificationType, native_enum=False),
        nullable=False,
    )
    channel: Mapped[NotificationChannel] = mapped_column(
        Enum(NotificationChannel, native_enum=False),
        nullable=False,
    )
    payload: Mapped[dict] = mapped_column(JSONB, nullable=False, default={})
    status: Mapped[NotificationStatus] = mapped_column(
        Enum(NotificationStatus, native_enum=False),
        default=NotificationStatus.PENDING,
        nullable=False,
    )
    scheduled_for: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    sent_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    dedupe_key: Mapped[str] = mapped_column(String(255), nullable=False)

    user: Mapped["User"] = relationship(back_populates="notification_queue")

    __table_args__ = (
        UniqueConstraint("dedupe_key", name="uq_notification_queue_dedupe_key"),
        Index("ix_notification_queue_user_id", "user_id"),
        Index("ix_notification_queue_status", "status"),
        Index("ix_notification_queue_scheduled_for", "scheduled_for"),
        Index("ix_notification_queue_type", "type"),
    )


class DeviceToken(Base, UUIDMixin, TimestampMixin):
    """Push targets (FCM tokens)."""

    __tablename__ = "device_tokens"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    platform: Mapped[str] = mapped_column(String(20), nullable=False)  # android, ios, web
    fcm_token: Mapped[str] = mapped_column(String(500), nullable=False)

    user: Mapped["User"] = relationship(back_populates="device_tokens")

    __table_args__ = (
        Index("ix_device_tokens_user_id", "user_id"),
        Index("ix_device_tokens_fcm_token", "fcm_token"),
    )


class ReportReason(str, enum.Enum):
    """Reason for reporting a listing."""

    WRONG_NUMBER = "wrong_number"
    SOLD = "sold"
    WRONG_DETAILS = "wrong_details"
    OTHER = "other"


class ReportStatus(str, enum.Enum):
    """Status of a user report."""

    PENDING = "pending"
    REVIEWED = "reviewed"
    RESOLVED = "resolved"
    REJECTED = "rejected"


class Report(Base, UUIDMixin, TimestampMixin):
    """User-flagged problems with listings."""

    __tablename__ = "reports"

    listing_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("listings.id", ondelete="CASCADE"),
        nullable=False,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    reason: Mapped[ReportReason] = mapped_column(
        Enum(ReportReason, native_enum=False),
        nullable=False,
    )
    note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[ReportStatus] = mapped_column(
        Enum(ReportStatus, native_enum=False),
        default=ReportStatus.PENDING,
        nullable=False,
    )

    listing: Mapped["Listing"] = relationship()
    user: Mapped["User"] = relationship(back_populates="reports")

    __table_args__ = (
        Index("ix_reports_listing_id", "listing_id"),
        Index("ix_reports_user_id", "user_id"),
        Index("ix_reports_status", "status"),
    )


class AdminReviewStatus(str, enum.Enum):
    """Status of admin review item."""

    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    NEEDS_MORE_INFO = "needs_more_info"


class AdminReview(Base, UUIDMixin, TimestampMixin):
    """Low-confidence data for manual review."""

    __tablename__ = "admin_review"

    listing_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("listings.id", ondelete="CASCADE"),
        nullable=False,
    )
    field: Mapped[str] = mapped_column(String(100), nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[AdminReviewStatus] = mapped_column(
        Enum(AdminReviewStatus, native_enum=False),
        default=AdminReviewStatus.PENDING,
        nullable=False,
    )

    __table_args__ = (
        Index("ix_admin_review_listing_id", "listing_id"),
        Index("ix_admin_review_status", "status"),
    )