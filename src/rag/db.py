import os

import psycopg
from dotenv import load_dotenv

load_dotenv()

SCHEMA = """
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS filings (
    accession    TEXT PRIMARY KEY,
    ticker       TEXT NOT NULL,
    form         TEXT NOT NULL,
    filing_date  DATE NOT NULL,
    source_url   TEXT NOT NULL,
    ingested_at  TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE IF NOT EXISTS chunks (
    chunk_id     TEXT PRIMARY KEY,
    pipeline     CHAR(1) NOT NULL,
    ticker       TEXT NOT NULL,
    form         TEXT NOT NULL,
    filing_date  DATE NOT NULL,
    filing_year  INT NOT NULL,
    item         TEXT NOT NULL,
    section      TEXT NOT NULL,
    source_url   TEXT NOT NULL,
    text         TEXT NOT NULL,
    embedding    vector(384)
);
"""


def connect():
    return psycopg.connect(os.environ["DATABASE_URL"])


def main():
    with connect() as conn:
        conn.execute(SCHEMA)
        ver = conn.execute(
            "SELECT extversion FROM pg_extension WHERE extname = 'vector'"
        ).fetchone()
        tables = conn.execute(
            "SELECT table_name FROM information_schema.tables WHERE table_schema = 'public'"
        ).fetchall()
    print("pgvector version:", ver[0])
    print("tables:", [t[0] for t in tables])


if __name__ == "__main__":
    main()
