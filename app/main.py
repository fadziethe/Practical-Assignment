"""Wiremit transfers service - FastAPI application (Task 3).

Endpoints:
    GET   /health
    POST  /transfers
    GET   /transfers/{id}
    PATCH /transfers/{id}/cancel
    GET   /customers
    GET   /customers/{id}/recipients
    GET   /customers/{id}/transfers?status=

A small web page (app/static/index.html) is served at / and uses these
endpoints to create and view transfers (the optional Web focus - see README).
"""

from contextlib import asynccontextmanager
from decimal import Decimal
from pathlib import Path

from fastapi import FastAPI, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse

from . import repository
from .db import close_pool, get_pool, open_pool
from .fees import calculate_fee
from .models import TransferCreate, TransferOut

STATIC_DIR = Path(__file__).resolve().parent / "static"

AMOUNT_MIN = Decimal("10")
AMOUNT_MAX = Decimal("1000")
ALLOWED_STATUSES = {"PENDING", "PAID", "FAILED", "CANCELLED"}


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Open the DB pool on startup, close it on shutdown."""
    open_pool()
    try:
        yield
    finally:
        close_pool()


app = FastAPI(title="Wiremit Transfers Service", version="1.0.0", lifespan=lifespan)


class ApiError(Exception):
    """Raised to return a clean JSON error with a specific status code."""

    def __init__(self, status_code: int, message: str):
        self.status_code = status_code
        self.message = message


@app.exception_handler(ApiError)
async def handle_api_error(request: Request, exc: ApiError):
    return JSONResponse(status_code=exc.status_code, content={"error": exc.message})


@app.exception_handler(RequestValidationError)
async def handle_validation_error(request: Request, exc: RequestValidationError):
    """Turn malformed/missing-field input into a 400 (the brief asks for 400)."""
    first = exc.errors()[0] if exc.errors() else {}
    field = ".".join(str(p) for p in first.get("loc", []) if p != "body")
    message = first.get("msg", "Invalid request body")
    detail = f"{field}: {message}" if field else message
    return JSONResponse(status_code=400, content={"error": detail})


def _to_out(row: dict) -> dict:
    """Serialise a transfer row to the camelCase API shape."""
    return TransferOut.model_validate(row).model_dump(by_alias=True, mode="json")


@app.get("/", include_in_schema=False)
def index():
    """Serve the transfers web page (the optional Web focus)."""
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/health")
def health():
    """Liveness check that also confirms the database is reachable."""
    try:
        with get_pool().connection() as conn:
            repository.ping(conn)
    except Exception as exc:  # noqa: BLE001 - we want any failure reported here
        return JSONResponse(
            status_code=503,
            content={"status": "error", "detail": "database unreachable"},
        )
    return {"status": "ok"}


@app.post("/transfers", status_code=201)
def create_transfer(body: TransferCreate):
    amount = body.amount

    # Validate the amount: positive, within range, at most 2 decimal places.
    if amount.as_tuple().exponent < -2:
        raise ApiError(400, "amount must have at most 2 decimal places")
    if amount < AMOUNT_MIN or amount > AMOUNT_MAX:
        raise ApiError(400, "amount must be between 10 and 1000 USD")

    with get_pool().connection() as conn:
        if repository.get_customer(conn, body.customer_id) is None:
            raise ApiError(400, f"customer {body.customer_id} does not exist")

        recipient = repository.get_recipient_for_customer(
            conn, body.recipient_id, body.customer_id
        )
        if recipient is None:
            raise ApiError(
                400,
                f"recipient {body.recipient_id} does not belong to "
                f"customer {body.customer_id}",
            )

        fee = calculate_fee(amount)
        total = amount + fee
        row = repository.insert_transfer(
            conn, body.customer_id, body.recipient_id, amount, fee, total
        )

    return _to_out(row)


@app.get("/transfers/{transfer_id}")
def get_transfer(transfer_id: int):
    with get_pool().connection() as conn:
        row = repository.get_transfer(conn, transfer_id)
    if row is None:
        raise ApiError(404, f"transfer {transfer_id} not found")
    return _to_out(row)


@app.patch("/transfers/{transfer_id}/cancel")
def cancel_transfer(transfer_id: int):
    with get_pool().connection() as conn:
        existing = repository.get_transfer(conn, transfer_id)
        if existing is None:
            raise ApiError(404, f"transfer {transfer_id} not found")
        if existing["status"] != "PENDING":
            raise ApiError(
                409,
                f"transfer {transfer_id} is {existing['status']} and cannot be cancelled",
            )
        row = repository.cancel_transfer(conn, transfer_id)
    return _to_out(row)


@app.get("/customers")
def list_customers():
    """List customers, so the web UI can offer a valid choice."""
    with get_pool().connection() as conn:
        return repository.list_customers(conn)


@app.get("/customers/{customer_id}/recipients")
def list_recipients(customer_id: int):
    """List a customer's recipients (camelCase on the wire)."""
    with get_pool().connection() as conn:
        if repository.get_customer(conn, customer_id) is None:
            raise ApiError(404, f"customer {customer_id} not found")
        rows = repository.list_recipients(conn, customer_id)
    return [
        {"id": r["id"], "customerId": r["customer_id"], "name": r["name"]}
        for r in rows
    ]


@app.get("/customers/{customer_id}/transfers")
def list_customer_transfers(
    customer_id: int,
    status: str | None = Query(default=None),
):
    if status is not None and status not in ALLOWED_STATUSES:
        raise ApiError(
            400,
            f"status must be one of {', '.join(sorted(ALLOWED_STATUSES))}",
        )

    with get_pool().connection() as conn:
        if repository.get_customer(conn, customer_id) is None:
            raise ApiError(404, f"customer {customer_id} not found")
        rows = repository.list_customer_transfers(conn, customer_id, status)

    return [_to_out(row) for row in rows]
