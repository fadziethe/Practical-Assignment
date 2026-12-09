"""Database connection pool.

A single psycopg connection pool is shared across requests. Rows come back as
dictionaries so the repository layer can read columns by name.
"""

from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from .config import database_url

_pool: ConnectionPool | None = None


def open_pool() -> ConnectionPool:
    """Open the global connection pool (idempotent)."""
    global _pool
    if _pool is None:
        _pool = ConnectionPool(
            conninfo=database_url(),
            min_size=1,
            max_size=10,
            kwargs={"row_factory": dict_row},
            open=True,
        )
    return _pool


def close_pool() -> None:
    """Close the global connection pool, if open."""
    global _pool
    if _pool is not None:
        _pool.close()
        _pool = None


def get_pool() -> ConnectionPool:
    """Return the open pool, opening it on first use."""
    return _pool if _pool is not None else open_pool()
