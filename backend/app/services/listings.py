"""Listing search, detail, filter metadata and stats."""

import base64
import uuid
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta, timezone
from typing import Any, Optional
from zoneinfo import ZoneInfo

from sqlalchemy import ColumnElement, and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import (
    AssetType,
    Bank,
    Listing,
    ListingEventType,
    ListingStatus,
    VehicleDetails,
)
from app.schemas.listing import (
    BankOut,
    BranchOut,
    ContactOut,
    CountItem,
    FilterMeta,
    ListingDetail,
    ListingPage,
    ListingSummary,
    Location,
    Money,
    PricePoint,
    PropertyOut,
    Stats,
    VehicleOut,
)

IST = ZoneInfo("Asia/Kolkata")
ACTIVE_STATUSES = (ListingStatus.UPCOMING, ListingStatus.LIVE)
MAX_LIMIT = 50

ASSET_LABELS = {
    AssetType.RESIDENTIAL: "Residential",
    AssetType.COMMERCIAL: "Commercial",
    AssetType.LAND: "Land / plot",
    AssetType.INDUSTRIAL: "Industrial",
    AssetType.CAR: "Car",
    AssetType.TWO_WHEELER: "Two-wheeler",
    AssetType.COMMERCIAL_VEHICLE: "Commercial vehicle",
    AssetType.MACHINERY: "Machinery",
}

_LAT = func.ST_Y(func.geometry(Listing.geo))
_LNG = func.ST_X(func.geometry(Listing.geo))


class SearchError(ValueError):
    """Invalid combination of search parameters."""


@dataclass
class SearchParams:
    q: Optional[str] = None
    state: Optional[str] = None
    district: Optional[str] = None
    city: Optional[str] = None
    pincode: Optional[str] = None
    asset_types: list[AssetType] = field(default_factory=list)
    banks: list[str] = field(default_factory=list)
    make: Optional[str] = None
    model: Optional[str] = None
    min_price: Optional[int] = None
    max_price: Optional[int] = None
    statuses: list[ListingStatus] = field(default_factory=list)
    auction_from: Optional[date] = None
    auction_to: Optional[date] = None
    lat: Optional[float] = None
    lng: Optional[float] = None
    radius_km: Optional[float] = None
    sort: str = "date"
    limit: int = 20
    cursor: Optional[str] = None


def _point(lat: float, lng: float) -> Any:
    return func.geography(func.ST_SetSRID(func.ST_MakePoint(lng, lat), 4326))


def encode_cursor(offset: int) -> str:
    return base64.urlsafe_b64encode(f"o:{offset}".encode()).decode()


def decode_cursor(cursor: Optional[str]) -> int:
    if not cursor:
        return 0
    try:
        text = base64.urlsafe_b64decode(cursor.encode()).decode()
        kind, value = text.split(":", 1)
        offset = int(value)
        if kind != "o" or offset < 0:
            raise ValueError
        return offset
    except (ValueError, UnicodeDecodeError) as exc:
        raise SearchError("Invalid cursor") from exc


def _conditions(p: SearchParams) -> list[ColumnElement[bool]]:
    conds: list[ColumnElement[bool]] = [Listing.canonical_id.is_(None)]
    conds.append(Listing.status.in_(p.statuses or ACTIVE_STATUSES))
    if p.q:
        like = f"%{p.q.strip()}%"
        conds.append(or_(Listing.title.ilike(like), Listing.address.ilike(like), Listing.city.ilike(like)))
    if p.state:
        conds.append(func.lower(Listing.state) == p.state.strip().lower())
    if p.district:
        conds.append(func.lower(Listing.district) == p.district.strip().lower())
    if p.city:
        conds.append(func.lower(Listing.city) == p.city.strip().lower())
    if p.pincode:
        conds.append(Listing.pincode == p.pincode.strip())
    if p.asset_types:
        conds.append(Listing.asset_type.in_(p.asset_types))
    if p.banks:
        conds.append(Listing.bank.has(func.upper(Bank.short_name).in_([b.upper() for b in p.banks])))
    if p.make or p.model:
        vehicle_conds = []
        if p.make:
            vehicle_conds.append(func.lower(VehicleDetails.make) == p.make.strip().lower())
        if p.model:
            vehicle_conds.append(func.lower(VehicleDetails.model) == p.model.strip().lower())
        conds.append(Listing.vehicle_details.has(and_(*vehicle_conds)))
    if p.min_price is not None:
        conds.append(Listing.reserve_price >= p.min_price)
    if p.max_price is not None:
        conds.append(Listing.reserve_price <= p.max_price)
    if p.auction_from:
        conds.append(Listing.auction_start >= datetime.combine(p.auction_from, time.min, tzinfo=IST))
    if p.auction_to:
        conds.append(Listing.auction_start < datetime.combine(p.auction_to + timedelta(days=1), time.min, tzinfo=IST))
    if p.radius_km is not None:
        if p.lat is None or p.lng is None:
            raise SearchError("radius_km needs lat and lng")
        conds.append(func.ST_DWithin(Listing.geo, _point(p.lat, p.lng), p.radius_km * 1000))
    return conds


def _ist(value: Optional[datetime]) -> Optional[datetime]:
    """Return times in India Standard Time (+05:30) for the apps."""
    return value.astimezone(IST) if value else None


def _summary(listing: Listing, lat: Optional[float], lng: Optional[float], distance_m: Optional[float] = None) -> ListingSummary:
    return ListingSummary(
        id=listing.id,
        title=listing.title,
        asset_type=listing.asset_type.value,
        status=listing.status.value,
        bank=BankOut(
            name=listing.bank.name,
            short_name=listing.bank.short_name,
            type=listing.bank.type.value,
            website=listing.bank.website,
        ),
        location=Location(
            address=listing.address,
            city=listing.city,
            district=listing.district,
            state=listing.state,
            pincode=listing.pincode,
            lat=lat,
            lng=lng,
        ),
        reserve_price=Money.of(listing.reserve_price),  # type: ignore[arg-type]
        emd_amount=Money.of(listing.emd_amount),
        auction_start=_ist(listing.auction_start),
        emd_last_date=listing.emd_last_date,
        distance_km=round(distance_m / 1000, 1) if distance_m is not None else None,
    )


async def search_listings(db: AsyncSession, p: SearchParams) -> ListingPage:
    if p.sort == "distance" and (p.lat is None or p.lng is None):
        raise SearchError("sort=distance needs lat and lng")
    limit = max(1, min(p.limit, MAX_LIMIT))
    offset = decode_cursor(p.cursor)
    conds = _conditions(p)

    distance = func.ST_Distance(Listing.geo, _point(p.lat, p.lng)) if p.lat is not None and p.lng is not None else None
    columns: list[Any] = [Listing, _LAT, _LNG]
    if distance is not None:
        columns.append(distance)

    order: list[Any]
    if p.sort == "price_asc":
        order = [Listing.reserve_price.asc(), Listing.id]
    elif p.sort == "price_desc":
        order = [Listing.reserve_price.desc(), Listing.id]
    elif p.sort == "distance":
        order = [distance, Listing.id]
    else:
        order = [Listing.auction_start.asc().nulls_last(), Listing.id]

    stmt = (
        select(*columns)
        .options(selectinload(Listing.bank))
        .where(*conds)
        .order_by(*order)
        .offset(offset)
        .limit(limit + 1)
    )
    rows = (await db.execute(stmt)).all()
    total = await db.scalar(select(func.count()).select_from(Listing).where(*conds)) or 0

    has_more = len(rows) > limit
    items = [
        _summary(row[0], row[1], row[2], row[3] if distance is not None else None)
        for row in rows[:limit]
    ]
    return ListingPage(
        items=items,
        total=total,
        next_cursor=encode_cursor(offset + limit) if has_more else None,
    )


async def get_listing(db: AsyncSession, listing_id: uuid.UUID) -> Optional[ListingDetail]:
    stmt = (
        select(Listing, _LAT, _LNG)
        .options(
            selectinload(Listing.bank),
            selectinload(Listing.branch),
            selectinload(Listing.contacts),
            selectinload(Listing.vehicle_details),
            selectinload(Listing.property_details),
            selectinload(Listing.images),
            selectinload(Listing.events),
        )
        .where(Listing.id == listing_id)
    )
    row = (await db.execute(stmt)).first()
    if row is None:
        return None
    listing, lat, lng = row

    related_rows = (
        await db.execute(
            select(Listing, _LAT, _LNG)
            .options(selectinload(Listing.bank))
            .where(
                Listing.id != listing.id,
                Listing.canonical_id.is_(None),
                Listing.status.in_(ACTIVE_STATUSES),
                Listing.asset_type == listing.asset_type,
                Listing.state == listing.state,
            )
            .order_by(Listing.auction_start.asc().nulls_last())
            .limit(4)
        )
    ).all()

    base = _summary(listing, lat, lng)
    v = listing.vehicle_details
    pr = listing.property_details
    return ListingDetail(
        **base.model_dump(),
        description=listing.description,
        branch=BranchOut(
            name=listing.branch.name, ifsc=listing.branch.ifsc, city=listing.branch.city, state=listing.branch.state
        )
        if listing.branch
        else None,
        bid_increment=Money.of(listing.bid_increment),
        inspection_date=listing.inspection_date,
        auction_end=_ist(listing.auction_end),
        notice_url=listing.notice_url,
        platform_url=listing.platform_url,
        contacts=[
            ContactOut(officer_name=c.officer_name, phone=c.phone, email=c.email, role=c.role)
            for c in listing.contacts
        ],
        vehicle=VehicleOut(
            make=v.make, model=v.model, variant=v.variant, year=v.year, fuel=v.fuel,
            km_driven=v.km_driven, registration_state=v.registration_state, yard_address=v.yard_address,
        )
        if v
        else None,
        property=PropertyOut(
            property_type=pr.property_type, area_sqft=pr.area_sqft, possession_type=pr.possession_type,
            floor=pr.floor, title_notes=pr.title_notes,
        )
        if pr
        else None,
        images=[img.url for img in sorted(listing.images, key=lambda i: i.order)],
        price_history=[
            PricePoint(at=e.at, old_value=e.old_value, new_value=e.new_value)
            for e in sorted(listing.events, key=lambda e: e.at)
            if e.event_type in (ListingEventType.PRICE_CHANGED, ListingEventType.RELISTED)
        ],
        related=[_summary(r[0], r[1], r[2]) for r in related_rows],
    )


def _active() -> list[ColumnElement[bool]]:
    return [Listing.canonical_id.is_(None), Listing.status.in_(ACTIVE_STATUSES)]


async def _counts(db: AsyncSession, column: Any, *extra: ColumnElement[bool], join: Any = None) -> list[tuple[Any, int]]:
    stmt = select(column, func.count()).select_from(Listing)
    if join is not None:
        stmt = stmt.join(join)
    stmt = stmt.where(*_active(), *extra, column.is_not(None)).group_by(column).order_by(func.count().desc(), column)
    return [(value, count) for value, count in (await db.execute(stmt)).all()]


async def filter_meta(db: AsyncSession, state: Optional[str] = None) -> FilterMeta:
    states = await _counts(db, Listing.state)
    districts = (
        await _counts(db, Listing.district, func.lower(Listing.state) == state.strip().lower())
        if state
        else []
    )
    assets = await _counts(db, Listing.asset_type)
    banks = (
        await db.execute(
            select(Bank.short_name, Bank.name, func.count())
            .select_from(Listing)
            .join(Bank, Listing.bank_id == Bank.id)
            .where(*_active())
            .group_by(Bank.short_name, Bank.name)
            .order_by(func.count().desc(), Bank.short_name)
        )
    ).all()
    makes = await _counts(db, VehicleDetails.make, join=VehicleDetails)
    low, high = (
        await db.execute(select(func.min(Listing.reserve_price), func.max(Listing.reserve_price)).where(*_active()))
    ).one()
    return FilterMeta(
        states=[CountItem(value=s, label=s, count=c) for s, c in states],
        districts=[CountItem(value=d, label=d, count=c) for d, c in districts],
        asset_types=[CountItem(value=a.value, label=ASSET_LABELS[a], count=c) for a, c in assets],
        banks=[CountItem(value=short, label=name, count=c) for short, name, c in banks],
        vehicle_makes=[CountItem(value=m, label=m, count=c) for m, c in makes],
        price={"min": low, "max": high},
    )


async def stats(db: AsyncSession) -> Stats:
    total = await db.scalar(select(func.count()).select_from(Listing).where(*_active())) or 0
    by_state = await _counts(db, Listing.state)
    by_asset = await _counts(db, Listing.asset_type)
    now = datetime.now(timezone.utc)
    next_week = await db.scalar(
        select(func.count())
        .select_from(Listing)
        .where(*_active(), Listing.auction_start >= now, Listing.auction_start < now + timedelta(days=7))
    ) or 0
    return Stats(
        total_active=total,
        by_state=[CountItem(value=s, label=s, count=c) for s, c in by_state],
        by_asset_type=[CountItem(value=a.value, label=ASSET_LABELS[a], count=c) for a, c in by_asset],
        auctions_next_7_days=next_week,
    )
