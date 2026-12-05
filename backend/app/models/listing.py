"""Listing and related models."""

import enum
import uuid
from datetime import date, datetime
from typing import Optional

from geoalchemy2 import Geography
from sqlalchemy import (
    BigInteger,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.models.base import TimestampMixin, UUIDMixin


class AssetType(str, enum.Enum):
    """Type of asset being auctioned."""

    RESIDENTIAL = "residential"
    COMMERCIAL = "commercial"
    LAND = "land"
    INDUSTRIAL = "industrial"
    CAR = "car"
    TWO_WHEELER = "two_wheeler"
    COMMERCIAL_VEHICLE = "commercial_vehicle"
    MACHINERY = "machinery"


class ListingStatus(str, enum.Enum):
    """Status of the auction listing."""

    UPCOMING = "upcoming"
    LIVE = "live"
    CLOSED = "closed"
    CANCELLED = "cancelled"
    RELISTED = "relisted"


class Listing(Base, UUIDMixin, TimestampMixin):
    """One canonical auction listing."""

    __tablename__ = "listings"

    bank_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("banks.id"),
        nullable=False,
    )
    branch_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("branches.id"),
        nullable=True,
    )
    asset_type: Mapped[AssetType] = mapped_column(
        Enum(AssetType, native_enum=False),
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    address: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    city: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    district: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    state: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    pincode: Mapped[Optional[str]] = mapped_column(String(6), nullable=True)
    # PostGIS point (lng, lat), SRID 4326. Spatial index is declared in __table_args__.
    geo: Mapped[Optional[object]] = mapped_column(
        Geography(geometry_type="POINT", srid=4326, spatial_index=False),
        nullable=True,
    )
    reserve_price: Mapped[int] = mapped_column(BigInteger, nullable=False)  # in rupees
    emd_amount: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)  # in rupees
    bid_increment: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)  # in rupees
    inspection_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    emd_last_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    auction_start: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    auction_end: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    status: Mapped[ListingStatus] = mapped_column(
        Enum(ListingStatus, native_enum=False),
        default=ListingStatus.UPCOMING,
        nullable=False,
    )
    notice_url: Mapped[Optional[str]] = mapped_column(String(1000), nullable=True)
    platform_url: Mapped[Optional[str]] = mapped_column(String(1000), nullable=True)
    canonical_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("listings.id"),
        nullable=True,
    )
    quality_score: Mapped[Optional[float]] = mapped_column(Numeric(3, 2), nullable=True)

    # Relationships
    bank: Mapped["Bank"] = relationship()
    branch: Mapped[Optional["Branch"]] = relationship()
    sources: Mapped[list["ListingSource"]] = relationship(
        back_populates="listing",
        cascade="all, delete-orphan",
    )
    contacts: Mapped[list["ListingContact"]] = relationship(
        back_populates="listing",
        cascade="all, delete-orphan",
    )
    vehicle_details: Mapped[Optional["VehicleDetails"]] = relationship(
        back_populates="listing",
        cascade="all, delete-orphan",
        uselist=False,
    )
    property_details: Mapped[Optional["PropertyDetails"]] = relationship(
        back_populates="listing",
        cascade="all, delete-orphan",
        uselist=False,
    )
    images: Mapped[list["ListingImage"]] = relationship(
        back_populates="listing",
        cascade="all, delete-orphan",
    )
    events: Mapped[list["ListingEvent"]] = relationship(
        back_populates="listing",
        cascade="all, delete-orphan",
    )
    relisted_from: Mapped[Optional["Listing"]] = relationship(
        remote_side="Listing.id",
        backref="relisted_to",
    )

    __table_args__ = (
        Index("ix_listings_bank_id", "bank_id"),
        Index("ix_listings_branch_id", "branch_id"),
        Index("ix_listings_asset_type", "asset_type"),
        Index("ix_listings_status", "status"),
        Index("ix_listings_state_district", "state", "district"),
        Index("ix_listings_city", "city"),
        Index("ix_listings_pincode", "pincode"),
        Index("ix_listings_auction_start", "auction_start"),
        Index("ix_listings_auction_end", "auction_end"),
        Index("ix_listings_reserve_price", "reserve_price"),
        Index("ix_listings_canonical_id", "canonical_id"),
        Index("ix_listings_status_asset_type_state", "status", "asset_type", "state"),
        Index("ix_listings_geo", "geo", postgresql_using="gist"),
        Index(
            "ix_listings_title_trgm",
            "title",
            postgresql_using="gin",
            postgresql_ops={"title": "gin_trgm_ops"},
        ),
        Index(
            "ix_listings_address_trgm",
            "address",
            postgresql_using="gin",
            postgresql_ops={"address": "gin_trgm_ops"},
        ),
    )


class ListingSource(Base, UUIDMixin, TimestampMixin):
    """Links one listing to every source it appears on."""

    __tablename__ = "listing_sources"

    listing_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("listings.id", ondelete="CASCADE"),
        nullable=False,
    )
    source_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("sources.id", ondelete="CASCADE"),
        nullable=False,
    )
    source_listing_id: Mapped[str] = mapped_column(String(255), nullable=False)
    url: Mapped[str] = mapped_column(String(1000), nullable=False)

    listing: Mapped["Listing"] = relationship(back_populates="sources")

    __table_args__ = (
        UniqueConstraint(
            "source_id", "source_listing_id", name="uq_listing_sources_source_listing"
        ),
        Index("ix_listing_sources_listing_id", "listing_id"),
        Index("ix_listing_sources_source_id", "source_id"),
    )


class ListingContact(Base, UUIDMixin, TimestampMixin):
    """Official contacts printed on the notice only."""

    __tablename__ = "listing_contacts"

    listing_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("listings.id", ondelete="CASCADE"),
        nullable=False,
    )
    officer_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    phone: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    role: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)

    listing: Mapped["Listing"] = relationship(back_populates="contacts")

    __table_args__ = (
        Index("ix_listing_contacts_listing_id", "listing_id"),
    )


class VehicleDetails(Base, UUIDMixin, TimestampMixin):
    """Extra fields for vehicles."""

    __tablename__ = "vehicle_details"

    listing_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("listings.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    make: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    model: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    variant: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    year: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    fuel: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    km_driven: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    registration_state: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    yard_address: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    listing: Mapped["Listing"] = relationship(back_populates="vehicle_details")


class PropertyDetails(Base, UUIDMixin, TimestampMixin):
    """Extra fields for property."""

    __tablename__ = "property_details"

    listing_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("listings.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    property_type: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    area_sqft: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    possession_type: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    floor: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    title_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    listing: Mapped["Listing"] = relationship(back_populates="property_details")


class ListingImage(Base, UUIDMixin, TimestampMixin):
    """Images from the official source."""

    __tablename__ = "listing_images"

    listing_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("listings.id", ondelete="CASCADE"),
        nullable=False,
    )
    url: Mapped[str] = mapped_column(String(1000), nullable=False)
    order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    listing: Mapped["Listing"] = relationship(back_populates="images")

    __table_args__ = (
        Index("ix_listing_images_listing_id", "listing_id"),
    )


class ListingEventType(str, enum.Enum):
    """Type of listing event."""

    NEW = "new"
    PRICE_CHANGED = "price_changed"
    DATE_CHANGED = "date_changed"
    CANCELLED = "cancelled"
    RELISTED = "relisted"
    CLOSED = "closed"


class ListingEvent(Base, UUIDMixin):
    """Change history for listings; drives alerts."""

    __tablename__ = "listing_events"

    listing_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("listings.id", ondelete="CASCADE"),
        nullable=False,
    )
    event_type: Mapped[ListingEventType] = mapped_column(
        Enum(ListingEventType, native_enum=False),
        nullable=False,
    )
    old_value: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    new_value: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    listing: Mapped["Listing"] = relationship(back_populates="events")

    __table_args__ = (
        Index("ix_listing_events_listing_id", "listing_id"),
        Index("ix_listing_events_event_type", "event_type"),
        Index("ix_listing_events_at", "at"),
    )