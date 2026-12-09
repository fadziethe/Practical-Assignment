"""Shared test fixtures.

The API tests run against a real PostgreSQL database (a separate "test"
database so we never touch dev data). Before each test we drop the schema and
reload schema.sql + seed.sql, so every test starts from the same known data.

Connection settings come from TEST_DATABASE_URL or DATABASE_URL; if neither is
set we fall back to a local database named wiremit_test, which CI and
docker-compose both provide.
"""

import os
import pathlib

import psycopg
import pytest
from psycopg.conninfo import conninfo_to_dict

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCHEMA_SQL = (ROOT / "schema.sql").read_text(encoding="utf-8")
SEED_SQL = (ROOT / "seed.sql").read_text(encoding="utf-8")

TEST_DATABASE_URL = (
    os.getenv("TEST_DATABASE_URL")
    or os.getenv("DATABASE_URL")
    or "postgresql://wiremit:wiremit@localhost:5432/wiremit_test"
)

# The application reads DATABASE_URL, so point it at the same test database.
os.environ["DATABASE_URL"] = TEST_DATABASE_URL


def _split_statements(sql: str):
    """Split a .sql file into individual statements.

    Our schema/seed files keep comments on their own lines and never put a
    semicolon inside a string or comment, so a simple split is enough.
    """
    lines = [ln for ln in sql.splitlines() if not ln.strip().startswith("--")]
    cleaned = "\n".join(lines)
    return [s.strip() for s in cleaned.split(";") if s.strip()]


def _ensure_database(url: str) -> None:
    """Create the target database if it does not exist yet."""
    info = conninfo_to_dict(url)
    dbname = info.get("dbname", "wiremit_test")
    admin = {**info, "dbname": "postgres"}
    with psycopg.connect(**admin, autocommit=True) as conn:
        exists = conn.execute(
            "SELECT 1 FROM pg_database WHERE datname = %s", (dbname,)
        ).fetchone()
        if not exists:
            conn.execute(f'CREATE DATABASE "{dbname}"')


def _reset_database(url: str) -> None:
    """Drop and reload the schema and sample data."""
    with psycopg.connect(url, autocommit=True) as conn:
        conn.execute("DROP SCHEMA IF EXISTS public CASCADE")
        conn.execute("CREATE SCHEMA public")
        for statement in _split_statements(SCHEMA_SQL):
            conn.execute(statement)
        for statement in _split_statements(SEED_SQL):
            conn.execute(statement)


@pytest.fixture()
def client():
    """A FastAPI TestClient backed by a freshly seeded test database."""
    from fastapi.testclient import TestClient

    from app.main import app

    _ensure_database(TEST_DATABASE_URL)
    _reset_database(TEST_DATABASE_URL)

    with TestClient(app) as test_client:
        yield test_client
