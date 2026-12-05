"""Seed the database with banks, a source and 20 SAMPLE listings.

Run:  python -m app.db.seed

All listings are fake and clearly marked "[Sample]". They contain no borrower
names, borrower addresses or loan account numbers. Safe to run more than once.
"""

import asyncio
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from typing import Optional
from zoneinfo import ZoneInfo

from geoalchemy2.elements import WKTElement
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import AsyncSessionLocal
from app.models import (
    AssetType,
    Bank,
    BankType,
    Branch,
    Listing,
    ListingContact,
    ListingStatus,
    PropertyDetails,
    Source,
    SourceAllowedStatus,
    SourceType,
    VehicleDetails,
)

IST = ZoneInfo("Asia/Kolkata")
SAMPLE_PREFIX = "[Sample]"

BANKS: list[tuple[str, str, BankType, str]] = [
    ("State Bank of India", "SBI", BankType.PSB, "https://sbi.co.in"),
    ("Punjab National Bank", "PNB", BankType.PSB, "https://www.pnbindia.in"),
    ("Bank of Baroda", "BOB", BankType.PSB, "https://www.bankofbaroda.in"),
    ("Canara Bank", "CANARA", BankType.PSB, "https://canarabank.com"),
    ("Union Bank of India", "UBI", BankType.PSB, "https://www.unionbankofindia.co.in"),
    ("Bank of India", "BOI", BankType.PSB, "https://bankofindia.co.in"),
    ("Indian Bank", "INDIAN", BankType.PSB, "https://www.indianbank.in"),
    ("HDFC Bank", "HDFC", BankType.PRIVATE, "https://www.hdfcbank.com"),
    ("ICICI Bank", "ICICI", BankType.PRIVATE, "https://www.icicibank.com"),
    ("Axis Bank", "AXIS", BankType.PRIVATE, "https://www.axisbank.com"),
]

# Fake branch per bank; IFSC codes contain "SEED" so they can never match a real branch.
BRANCH_CITY: dict[str, tuple[str, str, str, str]] = {
    "SBI": ("SBIN0SEED01", "Pune", "Pune", "Maharashtra"),
    "PNB": ("PUNB0SEED01", "Lucknow", "Lucknow", "Uttar Pradesh"),
    "BOB": ("BARB0SEED01", "Ahmedabad", "Ahmedabad", "Gujarat"),
    "CANARA": ("CNRB0SEED01", "Bengaluru", "Bengaluru Urban", "Karnataka"),
    "UBI": ("UBIN0SEED01", "Mumbai", "Mumbai Suburban", "Maharashtra"),
    "BOI": ("BKID0SEED01", "Nagpur", "Nagpur", "Maharashtra"),
    "INDIAN": ("IDIB0SEED01", "Chennai", "Chennai", "Tamil Nadu"),
    "HDFC": ("HDFC0SEED01", "Mumbai", "Mumbai City", "Maharashtra"),
    "ICICI": ("ICIC0SEED01", "Bengaluru", "Bengaluru Urban", "Karnataka"),
    "AXIS": ("UTIB0SEED01", "Surat", "Surat", "Gujarat"),
}


@dataclass
class SampleListing:
    bank: str
    asset_type: AssetType
    title: str
    city: str
    district: str
    state: str
    pincode: str
    lat: float
    lng: float
    reserve_price: int
    days_to_auction: int
    vehicle: Optional[dict] = None
    prop: Optional[dict] = None


SAMPLES: list[SampleListing] = [
    # Pune area (3 listings within 50 km of Pune city centre; used by the radius test)
    SampleListing("SBI", AssetType.RESIDENTIAL, "2 BHK flat, Kothrud", "Pune", "Pune", "Maharashtra", "411038", 18.5074, 73.8077, 6_200_000, 12, prop={"property_type": "Flat", "area_sqft": 950, "possession_type": "physical", "floor": "3"}),
    SampleListing("SBI", AssetType.CAR, "Maruti Suzuki Swift VXI 2019", "Pimpri-Chinchwad", "Pune", "Maharashtra", "411018", 18.6298, 73.7997, 380_000, 6, vehicle={"make": "Maruti Suzuki", "model": "Swift", "variant": "VXI", "year": 2019, "fuel": "Petrol", "km_driven": 52000, "registration_state": "Maharashtra"}),
    SampleListing("HDFC", AssetType.COMMERCIAL, "Office unit, Hinjewadi Phase 1", "Pune", "Pune", "Maharashtra", "411057", 18.5913, 73.7389, 9_800_000, 20, prop={"property_type": "Office", "area_sqft": 1200, "possession_type": "symbolic", "floor": "5"}),
    # Mumbai (about 120 km from Pune, outside a 50 km radius)
    SampleListing("UBI", AssetType.RESIDENTIAL, "1 BHK flat, Andheri East", "Mumbai", "Mumbai Suburban", "Maharashtra", "400069", 19.1136, 72.8697, 11_500_000, 15, prop={"property_type": "Flat", "area_sqft": 560, "possession_type": "physical", "floor": "7"}),
    SampleListing("HDFC", AssetType.COMMERCIAL, "Shop, Dadar West", "Mumbai", "Mumbai City", "Maharashtra", "400028", 19.0178, 72.8478, 24_000_000, 25, prop={"property_type": "Shop", "area_sqft": 400, "possession_type": "physical", "floor": "Ground"}),
    SampleListing("ICICI", AssetType.CAR, "Hyundai Creta SX 2021", "Thane", "Thane", "Maharashtra", "400601", 19.2183, 72.9781, 1_050_000, 9, vehicle={"make": "Hyundai", "model": "Creta", "variant": "SX", "year": 2021, "fuel": "Diesel", "km_driven": 41000, "registration_state": "Maharashtra"}),
    SampleListing("BOI", AssetType.LAND, "Residential plot, Wardha Road", "Nagpur", "Nagpur", "Maharashtra", "441108", 21.0560, 79.0530, 3_400_000, 30, prop={"property_type": "Plot", "area_sqft": 2400, "possession_type": "symbolic"}),
    # Uttar Pradesh
    SampleListing("PNB", AssetType.RESIDENTIAL, "3 BHK independent house, Gomti Nagar", "Lucknow", "Lucknow", "Uttar Pradesh", "226010", 26.8500, 81.0080, 8_700_000, 18, prop={"property_type": "Independent house", "area_sqft": 1800, "possession_type": "physical"}),
    SampleListing("PNB", AssetType.TWO_WHEELER, "Honda Activa 6G 2022", "Lucknow", "Lucknow", "Uttar Pradesh", "226001", 26.8467, 80.9462, 45_000, 5, vehicle={"make": "Honda", "model": "Activa 6G", "year": 2022, "fuel": "Petrol", "km_driven": 14000, "registration_state": "Uttar Pradesh"}),
    SampleListing("BOB", AssetType.INDUSTRIAL, "Industrial shed, Sector 63", "Noida", "Gautam Buddha Nagar", "Uttar Pradesh", "201301", 28.6270, 77.3790, 42_000_000, 35, prop={"property_type": "Industrial shed", "area_sqft": 6000, "possession_type": "symbolic"}),
    # Tamil Nadu
    SampleListing("INDIAN", AssetType.RESIDENTIAL, "2 BHK flat, Velachery", "Chennai", "Chennai", "Tamil Nadu", "600042", 12.9815, 80.2180, 5_600_000, 14, prop={"property_type": "Flat", "area_sqft": 1050, "possession_type": "physical", "floor": "2"}),
    SampleListing("INDIAN", AssetType.COMMERCIAL_VEHICLE, "Tata 407 Gold SFC 2020", "Chennai", "Chennai", "Tamil Nadu", "600099", 13.1143, 80.2329, 620_000, 8, vehicle={"make": "Tata", "model": "407 Gold SFC", "year": 2020, "fuel": "Diesel", "km_driven": 88000, "registration_state": "Tamil Nadu"}),
    SampleListing("CANARA", AssetType.MACHINERY, "CNC turning machine", "Coimbatore", "Coimbatore", "Tamil Nadu", "641021", 11.0168, 76.9558, 1_900_000, 22),
    # Gujarat
    SampleListing("BOB", AssetType.RESIDENTIAL, "3 BHK flat, Satellite", "Ahmedabad", "Ahmedabad", "Gujarat", "380015", 23.0300, 72.5170, 7_900_000, 16, prop={"property_type": "Flat", "area_sqft": 1550, "possession_type": "physical", "floor": "4"}),
    SampleListing("BOB", AssetType.LAND, "Agricultural land near Sanand", "Sanand", "Ahmedabad", "Gujarat", "382110", 22.9920, 72.3810, 15_000_000, 40, prop={"property_type": "Agricultural land", "area_sqft": 43560, "possession_type": "symbolic"}),
    SampleListing("AXIS", AssetType.COMMERCIAL, "Textile showroom, Ring Road", "Surat", "Surat", "Gujarat", "395002", 21.1890, 72.8350, 13_200_000, 27, prop={"property_type": "Showroom", "area_sqft": 2200, "possession_type": "physical", "floor": "1"}),
    # Karnataka
    SampleListing("CANARA", AssetType.RESIDENTIAL, "2 BHK flat, Whitefield", "Bengaluru", "Bengaluru Urban", "Karnataka", "560066", 12.9698, 77.7500, 6_900_000, 13, prop={"property_type": "Flat", "area_sqft": 1150, "possession_type": "physical", "floor": "6"}),
    SampleListing("ICICI", AssetType.CAR, "Honda City VX 2018", "Bengaluru", "Bengaluru Urban", "Karnataka", "560034", 12.9352, 77.6245, 520_000, 7, vehicle={"make": "Honda", "model": "City", "variant": "VX", "year": 2018, "fuel": "Petrol", "km_driven": 67000, "registration_state": "Karnataka"}),
    SampleListing("CANARA", AssetType.COMMERCIAL, "Ground floor shop, Jayanagar", "Bengaluru", "Bengaluru Urban", "Karnataka", "560041", 12.9250, 77.5938, 9_300_000, 19, prop={"property_type": "Shop", "area_sqft": 650, "possession_type": "physical", "floor": "Ground"}),
    SampleListing("SBI", AssetType.RESIDENTIAL, "Independent house, Vijayanagar", "Mysuru", "Mysuru", "Karnataka", "570017", 12.3270, 76.6210, 6_100_000, 24, prop={"property_type": "Independent house", "area_sqft": 1500, "possession_type": "physical"}),
]


async def _ensure_banks(session: AsyncSession) -> dict[str, Bank]:
    existing = {b.short_name: b for b in (await session.scalars(select(Bank))).all()}
    for name, short, btype, website in BANKS:
        if short not in existing:
            bank = Bank(name=name, short_name=short, type=btype, website=website)
            session.add(bank)
            existing[short] = bank
    await session.flush()
    return existing


async def _ensure_branches(session: AsyncSession, banks: dict[str, Bank]) -> dict[str, Branch]:
    existing = {b.ifsc: b for b in (await session.scalars(select(Branch))).all()}
    by_bank: dict[str, Branch] = {}
    for short, (ifsc, city, district, state) in BRANCH_CITY.items():
        branch = existing.get(ifsc)
        if branch is None:
            branch = Branch(
                bank_id=banks[short].id,
                name=f"{city} Main Branch (sample)",
                ifsc=ifsc,
                city=city,
                district=district,
                state=state,
            )
            session.add(branch)
        by_bank[short] = branch
    await session.flush()
    return by_bank


async def _ensure_source(session: AsyncSession) -> None:
    found = await session.scalar(select(Source).where(Source.name == "BAANKNET"))
    if found is None:
        session.add(
            Source(
                name="BAANKNET",
                base_url="https://baanknet.com",
                type=SourceType.BAANKNET,
                allowed_status=SourceAllowedStatus.UNKNOWN,
                robots_notes="Check robots.txt and terms before enabling the scraper (Phase 3).",
            )
        )


async def seed(session: AsyncSession) -> dict[str, int]:
    """Insert seed data. Idempotent: sample listings are only added once."""
    banks = await _ensure_banks(session)
    branches = await _ensure_branches(session, banks)
    await _ensure_source(session)

    sample_count = await session.scalar(
        select(func.count()).select_from(Listing).where(Listing.title.startswith(SAMPLE_PREFIX))
    )
    if not sample_count:
        today = datetime.now(IST).date()
        for i, s in enumerate(SAMPLES, start=1):
            auction_day: date = today + timedelta(days=s.days_to_auction)
            listing = Listing(
                bank_id=banks[s.bank].id,
                branch_id=branches[s.bank].id,
                asset_type=s.asset_type,
                title=f"{SAMPLE_PREFIX} {s.title}",
                description="Sample listing for development. Not a real auction.",
                address=f"{s.title.split(',')[-1].strip()}, {s.city}" if "," in s.title else s.city,
                city=s.city,
                district=s.district,
                state=s.state,
                pincode=s.pincode,
                geo=WKTElement(f"POINT({s.lng} {s.lat})", srid=4326),
                reserve_price=s.reserve_price,
                emd_amount=s.reserve_price // 10,
                bid_increment=max(10_000, s.reserve_price // 100),
                inspection_date=auction_day - timedelta(days=4),
                emd_last_date=auction_day - timedelta(days=1),
                auction_start=datetime.combine(auction_day, time(11, 0), tzinfo=IST),
                auction_end=datetime.combine(auction_day, time(16, 0), tzinfo=IST),
                status=ListingStatus.UPCOMING,
                notice_url=f"https://example.com/sample-notice/{i}",
            )
            listing.contacts.append(
                ListingContact(
                    officer_name="Authorised Officer (sample)",
                    phone=f"90000000{i:02d}",
                    email="authorised.officer@example.com",
                    role="Authorised Officer",
                )
            )
            if s.vehicle:
                listing.vehicle_details = VehicleDetails(
                    yard_address=f"Bank yard (sample), {s.city}", **s.vehicle
                )
            if s.prop:
                listing.property_details = PropertyDetails(**s.prop)
            session.add(listing)

    await session.commit()
    return {
        "banks": await session.scalar(select(func.count()).select_from(Bank)) or 0,
        "listings": await session.scalar(
            select(func.count()).select_from(Listing).where(Listing.title.startswith(SAMPLE_PREFIX))
        )
        or 0,
    }


async def main() -> None:
    async with AsyncSessionLocal() as session:
        counts = await seed(session)
    print(f"Seed complete: {counts['banks']} banks, {counts['listings']} sample listings")


if __name__ == "__main__":
    asyncio.run(main())
