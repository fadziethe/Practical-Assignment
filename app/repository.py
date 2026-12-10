"""Database access for the transfers service.

All SQL lives here, parameterised (never string-formatted) so the API layer
stays free of SQL and we are safe from injection. Functions take an open
psycopg connection and return dict rows (or None).
"""

from decimal import Decimal

_TRANSFER_COLS = "id, customer_id, recipient_id, amount, fee, total, status, created_at"


def ping(conn) -> None:
    """Raise if the database is not reachable."""
    conn.execute("SELECT 1")


def get_customer(conn, customer_id: int):
    """Return the customer row, or None."""
    return conn.execute(
        "SELECT id, name, email FROM customers WHERE id = %s",
        (customer_id,),
    ).fetchone()


def get_recipient_for_customer(conn, recipient_id: int, customer_id: int):
    """Return the recipient row only if it belongs to this customer, else None."""
    return conn.execute(
        "SELECT id, customer_id, name FROM recipients "
        "WHERE id = %s AND customer_id = %s",
        (recipient_id, customer_id),
    ).fetchone()


def list_customers(conn):
    """List all customers (used by the web UI to populate the picker)."""
    return conn.execute(
        "SELECT id, name, email FROM customers ORDER BY id"
    ).fetchall()


def list_recipients(conn, customer_id: int):
    """List a customer's recipients, so the web UI can offer a valid choice."""
    return conn.execute(
        "SELECT id, customer_id, name FROM recipients "
        "WHERE customer_id = %s ORDER BY id",
        (customer_id,),
    ).fetchall()


def insert_transfer(
    conn,
    customer_id: int,
    recipient_id: int,
    amount: Decimal,
    fee: Decimal,
    total: Decimal,
):
    """Insert a PENDING transfer and return the created row."""
    return conn.execute(
        f"INSERT INTO transfers (customer_id, recipient_id, amount, fee, total, status) "
        f"VALUES (%s, %s, %s, %s, %s, 'PENDING') "
        f"RETURNING {_TRANSFER_COLS}",
        (customer_id, recipient_id, amount, fee, total),
    ).fetchone()


def get_transfer(conn, transfer_id: int):
    """Return one transfer row, or None."""
    return conn.execute(
        f"SELECT {_TRANSFER_COLS} FROM transfers WHERE id = %s",
        (transfer_id,),
    ).fetchone()


def cancel_transfer(conn, transfer_id: int):
    """Set a PENDING transfer to CANCELLED and return the updated row.

    Returns None if the transfer was not PENDING (so nothing was updated).
    """
    return conn.execute(
        f"UPDATE transfers SET status = 'CANCELLED' "
        f"WHERE id = %s AND status = 'PENDING' "
        f"RETURNING {_TRANSFER_COLS}",
        (transfer_id,),
    ).fetchone()


def list_customer_transfers(conn, customer_id: int, status: str | None = None):
    """List a customer's transfers, newest first, optionally filtered by status."""
    if status is None:
        return conn.execute(
            f"SELECT {_TRANSFER_COLS} FROM transfers "
            f"WHERE customer_id = %s ORDER BY created_at DESC, id DESC",
            (customer_id,),
        ).fetchall()
    return conn.execute(
        f"SELECT {_TRANSFER_COLS} FROM transfers "
        f"WHERE customer_id = %s AND status = %s ORDER BY created_at DESC, id DESC",
        (customer_id, status),
    ).fetchall()
