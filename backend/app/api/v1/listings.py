"""Public listing endpoints: search, detail, filter metadata, stats."""

import uuid
from datetime import date
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.models import AssetType, ListingStatus
from app.schemas.listing import FilterMeta, ListingDetail, ListingPage, Stats
from app.services import listings as svc

router = APIRouter(tags=["listings"])


def api_error(status: int, code: str, message: str) -> HTTPException:
    return HTTPException(status_code=status, detail={"code": code, "message": message})


@router.get("/listings", response_model=ListingPage, summary="Search auction listings")
async def search_listings(
    q: Optional[str] = Query(None, max_length=100, description="Text in title, address or city"),
    state: Optional[str] = None,
    district: Optional[str] = None,
    city: Optional[str] = None,
    pincode: Optional[str] = Query(None, pattern=r"^\d{6}$"),
    asset_type: list[AssetType] = Query(default=[], description="Repeat for several types"),
    bank: list[str] = Query(default=[], description="Bank short name, e.g. SBI. Repeatable."),
    make: Optional[str] = None,
    model: Optional[str] = None,
    min_price: Optional[int] = Query(None, ge=0),
    max_price: Optional[int] = Query(None, ge=0),
    status: list[ListingStatus] = Query(default=[], description="Default: upcoming and live"),
    auction_from: Optional[date] = None,
    auction_to: Optional[date] = None,
    lat: Optional[float] = Query(None, ge=6, le=38, description="Latitude (India)"),
    lng: Optional[float] = Query(None, ge=68, le=98, description="Longitude (India)"),
    radius_km: Optional[float] = Query(None, gt=0, le=500),
    sort: Literal["date", "price_asc", "price_desc", "distance"] = "date",
    limit: int = Query(20, ge=1, le=svc.MAX_LIMIT),
    cursor: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
) -> ListingPage:
    if min_price is not None and max_price is not None and min_price > max_price:
        raise api_error(422, "invalid_price_range", "min_price cannot be more than max_price")
    params = svc.SearchParams(
        q=q, state=state, district=district, city=city, pincode=pincode,
        asset_types=asset_type, banks=bank, make=make, model=model,
        min_price=min_price, max_price=max_price, statuses=status,
        auction_from=auction_from, auction_to=auction_to,
        lat=lat, lng=lng, radius_km=radius_km, sort=sort, limit=limit, cursor=cursor,
    )
    try:
        return await svc.search_listings(db, params)
    except svc.SearchError as exc:
        raise api_error(422, "invalid_search", str(exc)) from exc


@router.get("/listings/{listing_id}", response_model=ListingDetail, summary="Listing detail")
async def listing_detail(listing_id: uuid.UUID, db: AsyncSession = Depends(get_db)) -> ListingDetail:
    detail = await svc.get_listing(db, listing_id)
    if detail is None:
        raise api_error(404, "listing_not_found", "No listing with this id")
    return detail


@router.get("/filters/meta", response_model=FilterMeta, summary="Filter options with counts")
async def filters_meta(
    state: Optional[str] = Query(None, description="Return this state's districts too"),
    db: AsyncSession = Depends(get_db),
) -> FilterMeta:
    return await svc.filter_meta(db, state)


@router.get("/stats", response_model=Stats, summary="Totals for the home page")
async def home_stats(db: AsyncSession = Depends(get_db)) -> Stats:
    return await svc.stats(db)
