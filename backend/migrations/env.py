"""Alembic environment configuration."""

import asyncio
import sys
from logging.config import fileConfig
from pathlib import Path

from alembic import context
from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config

# Add the backend directory to sys.path
sys.path.append(str(Path(__file__).resolve().parents[1]))

from app.core.config import get_settings
from app.db.session import Base

# Import all models to register them with Base.metadata
# This is needed for autogenerate to work
import app.models  # noqa: F401

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

settings = get_settings()
# Tests pass their own database URL via config.attributes["database_url"].
config.set_main_option(
    "sqlalchemy.url", config.attributes.get("database_url") or settings.DATABASE_URL
)

target_metadata = Base.metadata

# Tables to exclude from autogenerate (PostGIS system tables)
EXCLUDE_TABLES = {
    "spatial_ref_sys",
    "zip_lookup_base",
    "geocode_settings",
    "pagc_lex",
    "zip_lookup",
    "countysub_lookup",
    "pagc_rules",
    "geocode_settings_default",
    "cousub",
    "featnames",
    "tract",
    "zcta5",
    "layer",
    "county",
    "tabblock20",
    "state",
    "topology",
    "state_lookup",
    "tabblock",
    "bg",
    "addrfeat",
    "addr",
    "zip_state",
    "zip_lookup_all",
    "place_lookup",
    "place",
    "edges",
    "faces",
    "loader_lookuptables",
    "loader_variables",
    "loader_platform",
    "zip_state_loc",
    "direction_lookup",
    "street_type_lookup",
    "secondary_unit_lookup",
    "county_lookup",
    "pagc_gaz",
}


def include_object(object, name, type_, reflected, compare_to):
    """Filter out PostGIS system tables from autogenerate."""
    if type_ == "table" and name in EXCLUDE_TABLES:
        return False
    if type_ == "index" and name in EXCLUDE_TABLES:
        return False
    return True


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode."""
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
        compare_server_default=True,
        include_object=include_object,
    )

    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    """Run migrations with a database connection."""
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        compare_type=True,
        compare_server_default=True,
        include_object=include_object,
    )

    with context.begin_transaction():
        context.run_migrations()


async def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""
    connectable = async_engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)

    await connectable.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    asyncio.run(run_migrations_online())