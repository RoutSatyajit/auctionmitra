"""Database constraints and spatial search."""

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.seed import seed
from app.models import (
    Listing,
    NotificationChannel,
    NotificationQueue,
    NotificationType,
    User,
)

PUNE = (73.8567, 18.5204)  # (lng, lat)


async def test_notification_dedupe_key_is_unique(db_session: AsyncSession) -> None:
    user = User(auth_id="test-user-1", email="tester@example.com")
    db_session.add(user)
    await db_session.flush()

    def item() -> NotificationQueue:
        return NotificationQueue(
            user_id=user.id,
            type=NotificationType.NEW_MATCH,
            channel=NotificationChannel.PUSH,
            payload={},
            dedupe_key="user1:listing1:new_match",
        )

    db_session.add(item())
    await db_session.flush()
    db_session.add(item())
    with pytest.raises(IntegrityError):
        await db_session.flush()
    await db_session.rollback()


async def test_radius_search_returns_only_nearby_listings(db_session: AsyncSession) -> None:
    await seed(db_session)
    centre = func.ST_SetSRID(func.ST_MakePoint(*PUNE), 4326)
    nearby = (
        await db_session.scalars(
            select(Listing).where(
                func.ST_DWithin(Listing.geo, func.Geography(centre), 50_000)
            )
        )
    ).all()

    assert len(nearby) == 3
    assert {listing.district for listing in nearby} == {"Pune"}

    wider = await db_session.scalar(
        select(func.count())
        .select_from(Listing)
        .where(func.ST_DWithin(Listing.geo, func.Geography(centre), 200_000))
    )
    assert wider > 3  # Mumbai / Thane listings appear within 200 km
