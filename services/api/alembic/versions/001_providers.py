"""providers table with pgvector and FTS

Revision ID: 001
Revises:
Create Date: 2026-04-24

"""

from typing import Sequence, Union

from alembic import op

revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.execute("""
CREATE TABLE providers (
    id bigserial PRIMARY KEY,
    source_key text NOT NULL UNIQUE,
    first_name text,
    last_name text,
    clinic_name text,
    location text,
    speciality text,
    address text,
    phone text,
    email text,
    postal_code text,
    county text,
    years_experience integer,
    education text,
    languages jsonb,
    availability text,
    rating double precision,
    search_document text,
    search_vector tsvector GENERATED ALWAYS AS (
        to_tsvector('english', coalesce(search_document, ''))
    ) STORED,
    embedding vector(384)
);
""")
    op.execute("CREATE INDEX ix_providers_search_vector ON providers USING gin (search_vector)")
    op.execute("CREATE INDEX ix_providers_last_name ON providers (last_name)")
    op.execute("CREATE INDEX ix_providers_first_name ON providers (first_name)")
    op.execute("CREATE INDEX ix_providers_location ON providers (location)")
    op.execute("CREATE INDEX ix_providers_speciality ON providers (speciality)")


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS providers")
    op.execute("DROP EXTENSION IF EXISTS vector")
