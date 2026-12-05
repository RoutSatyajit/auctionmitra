"""Bank and branch models."""

import enum
import uuid
from typing import Optional

from sqlalchemy import Enum, ForeignKey, Index, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.models.base import TimestampMixin, UUIDMixin


class BankType(str, enum.Enum):
    """Type of bank."""

    PSB = "psb"  # Public Sector Bank
    PRIVATE = "private"
    NBFC = "nbfc"
    COOPERATIVE = "cooperative"


class Bank(Base, UUIDMixin, TimestampMixin):
    """Bank master list."""

    __tablename__ = "banks"

    name: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    short_name: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    type: Mapped[BankType] = mapped_column(
        Enum(BankType, native_enum=False),
        nullable=False,
    )
    website: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    branches: Mapped[list["Branch"]] = relationship(back_populates="bank")

    __table_args__ = (
        Index("ix_banks_type", "type"),
        Index("ix_banks_short_name", "short_name"),
    )


class Branch(Base, UUIDMixin, TimestampMixin):
    """Branch directory from public IFSC data."""

    __tablename__ = "branches"

    bank_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("banks.id", ondelete="CASCADE"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    ifsc: Mapped[str] = mapped_column(String(11), nullable=False, unique=True)
    address: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    city: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    district: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    state: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    pincode: Mapped[Optional[str]] = mapped_column(String(6), nullable=True)

    bank: Mapped["Bank"] = relationship(back_populates="branches")

    __table_args__ = (
        Index("ix_branches_bank_id", "bank_id"),
        Index("ix_branches_ifsc", "ifsc"),
        Index("ix_branches_state_district", "state", "district"),
        Index("ix_branches_pincode", "pincode"),
    )