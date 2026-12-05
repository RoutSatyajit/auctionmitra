"""Test fixtures.

Database tests run against a separate database, `<main db>_test`, created fresh
for each test session from the DATABASE_URL server (Docker or CI Postgres).
The main development database is never touched.
"""

from collections.abc import AsyncIterator, Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import get_settings

BACKEND_DIR = Path(__file__).resolve().parents[1]


def _urls() -> tuple[str, str, str]:
    """Return (async test db url, sync test db url, sync admin url)."""
    main = make_url(get_settings().DATABASE_URL)
    test_db = f"{main.database}_test"
    async_url = main.set(database=test_db)
    sync_url = async_url.set(drivername="postgresql+psycopg2")
    admin_url = main.set(drivername="postgresql+psycopg2", database="postgres")
    return (
        async_url.render_as_string(hide_password=False),
        sync_url.render_as_string(hide_password=False),
        admin_url.render_as_string(hide_password=False),
    )


def alembic_config(async_url: str) -> Config:
    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_DIR / "migrations"))
    cfg.attributes["database_url"] = async_url
    return cfg


@pytest.fixture(scope="session")
def test_db_urls() -> Iterator[dict[str, str]]:
    """Create an empty test database, migrate it to head, drop it at the end."""
    async_url, sync_url, admin_url = _urls()
    db_name = make_url(async_url).database
    admin = create_engine(admin_url, isolation_level="AUTOCOMMIT")
    with admin.connect() as conn:
        conn.execute(text(f'DROP DATABASE IF EXISTS "{db_name}" WITH (FORCE)'))
        conn.execute(text(f'CREATE DATABASE "{db_name}"'))
    command.upgrade(alembic_config(async_url), "head")
    yield {"async": async_url, "sync": sync_url}
    with admin.connect() as conn:
        conn.execute(text(f'DROP DATABASE IF EXISTS "{db_name}" WITH (FORCE)'))
    admin.dispose()


@pytest.fixture
async def db_session(test_db_urls: dict[str, str]) -> AsyncIterator[AsyncSession]:
    """A session on a clean (truncated) test database."""
    engine = create_async_engine(test_db_urls["async"])
    async with engine.begin() as conn:
        tables = (
            await conn.execute(
                text(
                    "SELECT tablename FROM pg_tables WHERE schemaname = 'public' "
                    "AND tablename NOT IN ('alembic_version', 'spatial_ref_sys')"
                )
            )
        ).scalars().all()
        if tables:
            await conn.execute(
                text("TRUNCATE " + ", ".join(f'"{t}"' for t in tables) + " CASCADE")
            )
    session = async_sessionmaker(engine, expire_on_commit=False)()
    try:
        yield session
    finally:
        await session.close()
        await engine.dispose()
