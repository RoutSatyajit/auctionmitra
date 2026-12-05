"""Migrations build the full schema on an empty database and can be rolled back."""

from sqlalchemy import create_engine, inspect, text

from alembic import command
from tests.conftest import alembic_config

EXPECTED_TABLES = {
    "sources", "raw_documents", "banks", "branches", "listings", "listing_sources",
    "listing_contacts", "vehicle_details", "property_details", "listing_images",
    "listing_events", "users", "saved_searches", "watchlist", "notification_queue",
    "device_tokens", "reports", "admin_review",
}


def test_downgrade_to_empty_and_upgrade_to_head(test_db_urls: dict[str, str]) -> None:
    cfg = alembic_config(test_db_urls["async"])
    command.downgrade(cfg, "base")
    command.upgrade(cfg, "head")

    engine = create_engine(test_db_urls["sync"])
    try:
        insp = inspect(engine)
        assert EXPECTED_TABLES <= set(insp.get_table_names())

        with engine.connect() as conn:
            extensions = set(conn.execute(text("SELECT extname FROM pg_extension")).scalars())
            assert {"postgis", "pg_trgm"} <= extensions
            geo_type = conn.execute(
                text(
                    "SELECT udt_name FROM information_schema.columns "
                    "WHERE table_name = 'listings' AND column_name = 'geo'"
                )
            ).scalar()
            assert geo_type == "geography"

        index_names = {i["name"] for i in insp.get_indexes("listings")}
        assert {"ix_listings_geo", "ix_listings_title_trgm", "ix_listings_address_trgm"} <= index_names

        fk_targets = {
            (fk["constrained_columns"][0], fk["referred_table"])
            for fk in insp.get_foreign_keys("raw_documents") + insp.get_foreign_keys("branches")
        }
        assert ("source_id", "sources") in fk_targets
        assert ("bank_id", "banks") in fk_targets

        listing_cols = {c["name"] for c in insp.get_columns("listings")}
        assert not {"borrower_name", "borrower_address", "loan_account_number"} & listing_cols
    finally:
        engine.dispose()
