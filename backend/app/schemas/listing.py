"""API response schemas for listings."""

import uuid
from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel

from app.utils.money import format_inr, format_inr_short


class Money(BaseModel):
    amount: int
    formatted: str
    short: str

    @classmethod
    def of(cls, amount: Optional[int]) -> Optional["Money"]:
        if amount is None:
            return None
        return cls(amount=amount, formatted=format_inr(amount) or "", short=format_inr_short(amount) or "")


class BankOut(BaseModel):
    name: str
    short_name: str
    type: str
    website: Optional[str] = None


class Location(BaseModel):
    address: Optional[str] = None
    city: Optional[str] = None
    district: Optional[str] = None
    state: Optional[str] = None
    pincode: Optional[str] = None
    lat: Optional[float] = None
    lng: Optional[float] = None


class ListingSummary(BaseModel):
    id: uuid.UUID
    title: str
    asset_type: str
    status: str
    bank: BankOut
    location: Location
    reserve_price: Money
    emd_amount: Optional[Money] = None
    auction_start: Optional[datetime] = None
    emd_last_date: Optional[date] = None
    distance_km: Optional[float] = None


class ListingPage(BaseModel):
    items: list[ListingSummary]
    total: int
    next_cursor: Optional[str] = None


class ContactOut(BaseModel):
    officer_name: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    role: Optional[str] = None


class BranchOut(BaseModel):
    name: str
    ifsc: str
    city: Optional[str] = None
    state: Optional[str] = None


class VehicleOut(BaseModel):
    make: Optional[str] = None
    model: Optional[str] = None
    variant: Optional[str] = None
    year: Optional[int] = None
    fuel: Optional[str] = None
    km_driven: Optional[int] = None
    registration_state: Optional[str] = None
    yard_address: Optional[str] = None


class PropertyOut(BaseModel):
    property_type: Optional[str] = None
    area_sqft: Optional[int] = None
    possession_type: Optional[str] = None
    floor: Optional[str] = None
    title_notes: Optional[str] = None


class PricePoint(BaseModel):
    at: datetime
    old_value: Optional[str] = None
    new_value: Optional[str] = None


class ListingDetail(ListingSummary):
    description: Optional[str] = None
    branch: Optional[BranchOut] = None
    bid_increment: Optional[Money] = None
    inspection_date: Optional[date] = None
    auction_end: Optional[datetime] = None
    notice_url: Optional[str] = None
    platform_url: Optional[str] = None
    contacts: list[ContactOut] = []
    vehicle: Optional[VehicleOut] = None
    property: Optional[PropertyOut] = None
    images: list[str] = []
    price_history: list[PricePoint] = []
    related: list[ListingSummary] = []
    disclaimer: str = (
        "The bank conducts this auction. AuctionMitra only shows public information. "
        "Verify every detail with the bank before you bid."
    )


class CountItem(BaseModel):
    value: str
    label: str
    count: int


class FilterMeta(BaseModel):
    states: list[CountItem]
    districts: list[CountItem]
    asset_types: list[CountItem]
    banks: list[CountItem]
    vehicle_makes: list[CountItem]
    price: dict[str, Optional[int]]


class Stats(BaseModel):
    total_active: int
    by_state: list[CountItem]
    by_asset_type: list[CountItem]
    auctions_next_7_days: int
