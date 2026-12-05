"""Seed data loads, is idempotent and contains no personal data."""

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.seed import SAMPLE_PREFIX, seed
from app.models import Bank, Listing, ListingContact


async def test_seed_loads_banks_and_listings(db_session: AsyncSession) -> None:
    counts = await seed(db_session)
    assert counts == {"banks": 10, "listings": 20}

    states = set((await db_session.scalars(select(Listing.state).distinct())).all())
    assert {"Maharashtra", "Uttar Pradesh", "Tamil Nadu", "Gujarat", "Karnataka"} <= states

    titles = (await db_session.scalars(select(Listing.title))).all()
    assert all(t.startswith(SAMPLE_PREFIX) for t in titles)

    missing_geo = await db_session.scalar(
        select(func.count()).select_from(Listing).where(Listing.geo.is_(None))
    )
    assert missing_geo == 0

    officers = set((await db_session.scalars(select(ListingContact.officer_name))).all())
    assert officers == {"Authorised Officer (sample)"}


async def test_seed_is_idempotent(db_session: AsyncSession) -> None:
    await seed(db_session)
    counts = await seed(db_session)
    assert counts == {"banks": 10, "listings": 20}
    assert await db_session.scalar(select(func.count()).select_from(Bank)) == 10
