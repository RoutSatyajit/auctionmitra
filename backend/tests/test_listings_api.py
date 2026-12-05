"""Phase 5 API tests on the 20 seeded sample listings."""

import uuid
from collections.abc import AsyncIterator

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.seed import seed
from app.db.session import get_db
from app.main import app
from app.utils.money import format_inr, format_inr_short

PUNE = {"lat": 18.5204, "lng": 73.8567}


@pytest.fixture
async def client(db_session: AsyncSession) -> AsyncIterator[httpx.AsyncClient]:
    await seed(db_session)
    db_session.expunge_all()  # API reads fresh rows, not objects cached by the seed

    async def _db() -> AsyncIterator[AsyncSession]:
        yield db_session

    app.dependency_overrides[get_db] = _db
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
        yield c
    app.dependency_overrides.clear()


def test_indian_money_format() -> None:
    assert format_inr(6_200_000) == "₹62,00,000"
    assert format_inr(999) == "₹999"
    assert format_inr(24_000_000) == "₹2,40,00,000"
    assert format_inr_short(6_200_000) == "₹62 lakh"
    assert format_inr_short(24_000_000) == "₹2.4 crore"
    assert format_inr_short(45_000) == "₹45,000"


async def test_search_returns_all_active_listings_paged(client: httpx.AsyncClient) -> None:
    first = (await client.get("/api/v1/listings", params={"limit": 15})).json()
    assert first["total"] == 20
    assert len(first["items"]) == 15
    assert first["next_cursor"]

    second = (await client.get("/api/v1/listings", params={"limit": 15, "cursor": first["next_cursor"]})).json()
    assert len(second["items"]) == 5
    assert second["next_cursor"] is None
    ids = {i["id"] for i in first["items"]} | {i["id"] for i in second["items"]}
    assert len(ids) == 20


async def test_filters_by_state_type_and_price(client: httpx.AsyncClient) -> None:
    body = (await client.get("/api/v1/listings", params={"state": "maharashtra", "asset_type": "residential"})).json()
    assert body["total"] == 2
    assert {i["location"]["state"] for i in body["items"]} == {"Maharashtra"}

    cars = (await client.get("/api/v1/listings", params={"asset_type": ["car", "two_wheeler"]})).json()
    assert {i["asset_type"] for i in cars["items"]} == {"car", "two_wheeler"}

    cheap = (await client.get("/api/v1/listings", params={"max_price": 500_000, "sort": "price_asc"})).json()
    prices = [i["reserve_price"]["amount"] for i in cheap["items"]]
    assert prices == sorted(prices) and max(prices) <= 500_000
    assert cheap["items"][0]["reserve_price"]["formatted"].startswith("₹")


async def test_bank_and_vehicle_make_filters(client: httpx.AsyncClient) -> None:
    sbi = (await client.get("/api/v1/listings", params={"bank": "sbi"})).json()
    assert sbi["total"] == 3 and {i["bank"]["short_name"] for i in sbi["items"]} == {"SBI"}

    honda = (await client.get("/api/v1/listings", params={"make": "Honda"})).json()
    assert honda["total"] == 2


async def test_text_search(client: httpx.AsyncClient) -> None:
    body = (await client.get("/api/v1/listings", params={"q": "whitefield"})).json()
    assert body["total"] == 1
    assert "Whitefield" in body["items"][0]["title"]


async def test_near_me_radius_and_distance_sort(client: httpx.AsyncClient) -> None:
    body = (await client.get("/api/v1/listings", params={**PUNE, "radius_km": 50, "sort": "distance"})).json()
    assert body["total"] == 3
    distances = [i["distance_km"] for i in body["items"]]
    assert distances == sorted(distances) and distances[-1] <= 50
    assert all(i["location"]["lat"] and i["location"]["lng"] for i in body["items"])
    assert all(i["auction_start"].endswith("+05:30") for i in body["items"])
    swift = next(i for i in body["items"] if "Swift" in i["title"])
    assert swift["location"]["address"] == "Pimpri-Chinchwad"


async def test_listing_detail(client: httpx.AsyncClient) -> None:
    search = (await client.get("/api/v1/listings", params={"q": "Swift"})).json()
    listing_id = search["items"][0]["id"]

    detail = (await client.get(f"/api/v1/listings/{listing_id}")).json()
    assert detail["vehicle"]["make"] == "Maruti Suzuki"
    assert detail["contacts"][0]["role"] == "Authorised Officer"
    assert detail["branch"]["ifsc"].startswith("SBIN0SEED")
    assert detail["emd_amount"]["amount"] == detail["reserve_price"]["amount"] // 10
    assert "bank conducts this auction" in detail["disclaimer"]
    assert "borrower" not in str(detail).lower()


async def test_errors_use_standard_format(client: httpx.AsyncClient) -> None:
    missing = await client.get(f"/api/v1/listings/{uuid.uuid4()}")
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "listing_not_found"

    no_point = await client.get("/api/v1/listings", params={"radius_km": 10})
    assert no_point.status_code == 422
    assert no_point.json()["error"]["code"] == "invalid_search"

    bad_pin = await client.get("/api/v1/listings", params={"pincode": "12"})
    assert bad_pin.status_code == 422
    assert bad_pin.json()["error"]["code"] == "validation_error"

    bad_range = await client.get("/api/v1/listings", params={"min_price": 10, "max_price": 5})
    assert bad_range.json()["error"]["code"] == "invalid_price_range"


async def test_filter_meta_and_stats(client: httpx.AsyncClient) -> None:
    meta = (await client.get("/api/v1/filters/meta", params={"state": "Karnataka"})).json()
    assert len(meta["states"]) == 5
    assert {d["value"] for d in meta["districts"]} == {"Bengaluru Urban", "Mysuru"}
    assert sum(b["count"] for b in meta["banks"]) == 20
    assert {m["value"] for m in meta["vehicle_makes"]} >= {"Honda", "Hyundai"}
    assert meta["price"]["min"] == 45_000

    stats = (await client.get("/api/v1/stats")).json()
    assert stats["total_active"] == 20
    assert stats["auctions_next_7_days"] >= 2  # Swift (6 days) and Activa (5 days)
