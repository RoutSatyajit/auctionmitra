"""PostGIS + pg_trgm extensions, real geography column, trigram indexes, missing FKs.

Revision ID: a2b3c4d5e6f7
Revises: f176f20b677d
Create Date: 2026-12-05
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "a2b3c4d5e6f7"
down_revision: Union[str, None] = "f176f20b677d"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS postgis")
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")

    # listings.geo: text -> geography(Point, 4326). Existing WKT text is converted.
    op.execute(
        "ALTER TABLE listings ALTER COLUMN geo TYPE geography(Point, 4326) "
        "USING CASE WHEN geo IS NULL OR geo = '' THEN NULL "
        "ELSE ST_GeogFromText(geo) END"
    )
    op.create_index("ix_listings_geo", "listings", ["geo"], postgresql_using="gist")

    # Fuzzy search / dedupe
    op.create_index(
        "ix_listings_title_trgm",
        "listings",
        ["title"],
        postgresql_using="gin",
        postgresql_ops={"title": "gin_trgm_ops"},
    )
    op.create_index(
        "ix_listings_address_trgm",
        "listings",
        ["address"],
        postgresql_using="gin",
        postgresql_ops={"address": "gin_trgm_ops"},
    )

    # Amounts in rupees can exceed the 32-bit integer limit (~Rs 214 crore).
    for col in ("reserve_price", "emd_amount", "bid_increment"):
        op.alter_column("listings", col, type_=sa.BigInteger(), existing_type=sa.Integer())

    # Missing foreign keys
    op.create_foreign_key(
        "fk_raw_documents_source_id",
        "raw_documents",
        "sources",
        ["source_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.create_foreign_key(
        "fk_branches_bank_id",
        "branches",
        "banks",
        ["bank_id"],
        ["id"],
        ondelete="CASCADE",
    )


def downgrade() -> None:
    op.drop_constraint("fk_branches_bank_id", "branches", type_="foreignkey")
    op.drop_constraint("fk_raw_documents_source_id", "raw_documents", type_="foreignkey")
    for col in ("reserve_price", "emd_amount", "bid_increment"):
        op.alter_column("listings", col, type_=sa.Integer(), existing_type=sa.BigInteger())
    op.drop_index("ix_listings_address_trgm", table_name="listings")
    op.drop_index("ix_listings_title_trgm", table_name="listings")
    op.drop_index("ix_listings_geo", table_name="listings")
    op.execute(
        "ALTER TABLE listings ALTER COLUMN geo TYPE varchar "
        "USING CASE WHEN geo IS NULL THEN NULL ELSE ST_AsText(geo) END"
    )
    # Extensions are left installed: other objects may depend on them.
