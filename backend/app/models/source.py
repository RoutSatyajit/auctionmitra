"""Source models for scrapers."""

import enum
import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, Enum, ForeignKey, Index, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base
from app.models.base import TimestampMixin, UUIDMixin


class SourceType(str, enum.Enum):
    """Type of data source."""

    BAANKNET = "baanknet"
    BANK_PORTAL = "bank_portal"
    VEHICLE_PORTAL = "vehicle_portal"
    PDF_NOTICE = "pdf_notice"


class SourceAllowedStatus(str, enum.Enum):
    """Whether scraping is allowed for this source."""

    ALLOWED = "allowed"
    BLOCKED = "blocked"
    UNKNOWN = "unknown"


class Source(Base, UUIDMixin, TimestampMixin):
    """Registry of scraped sources."""

    __tablename__ = "sources"

    name: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    base_url: Mapped[str] = mapped_column(String(500), nullable=False)
    type: Mapped[SourceType] = mapped_column(
        Enum(SourceType, native_enum=False),
        nullable=False,
    )
    allowed_status: Mapped[SourceAllowedStatus] = mapped_column(
        Enum(SourceAllowedStatus, native_enum=False),
        default=SourceAllowedStatus.UNKNOWN,
        nullable=False,
    )
    robots_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    last_run_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    health: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    __table_args__ = (
        Index("ix_sources_type", "type"),
        Index("ix_sources_allowed_status", "allowed_status"),
    )


class RawDocument(Base, UUIDMixin, TimestampMixin):
    """Raw page or PDF snapshots for re-parsing."""

    __tablename__ = "raw_documents"

    source_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("sources.id", ondelete="CASCADE"),
        nullable=False,
    )
    url: Mapped[str] = mapped_column(String(1000), nullable=False)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    storage_path: Mapped[str] = mapped_column(String(500), nullable=False)
    fetched_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    __table_args__ = (
        UniqueConstraint("source_id", "url", name="uq_raw_documents_source_url"),
        Index("ix_raw_documents_source_id", "source_id"),
        Index("ix_raw_documents_fetched_at", "fetched_at"),
    )