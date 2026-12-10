# Wiremit Transfers Service

The first version of Wiremit's transfers service. Customers send money in USD to
recipients they have saved. Wiremit charges a fee of **3% of the amount, with a
minimum fee of USD 2.00**; the customer pays the amount plus the fee. Amounts
must be between **USD 10 and USD 1,000**.

Built for the Graduate Trainee (Engineering) take-home practical.

## Where I focused, and why

I focused on the **backend: a clean, well-validated API with thorough tests**,
backed by a carefully constrained database. Every business rule (amount range,
"recipient belongs to the customer", valid statuses, `total = amount + fee`) is
enforced in **both** the API and the database schema, and the API has an
automated test for each endpoint and each error path. All five tasks are
implemented and working.

As a secondary focus (the **Web** option from the brief), there is also a small
single-page web UI at <http://localhost:8000> that uses the API to create, view
and cancel transfers. It is plain HTML/CSS/JavaScript with no build step, served
by the API itself (same origin, so no CORS needed), and it is a nice way to see
the service working end to end.

## Tech stack

| Area      | Choice                                                        |
|-----------|---------------------------------------------------------------|
| Language  | Python 3.12                                                   |
| API       | FastAPI (Pydantic validation, automatic OpenAPI docs)        |
| Database  | PostgreSQL 16, accessed with `psycopg` 3 using parameterised SQL |
| Money     | `Decimal` end to end; `NUMERIC(10,2)` in the database         |
| Tests     | `pytest` against a real PostgreSQL instance                   |
| Run       | Docker + docker-compose                                       |
| CI        | GitHub Actions (runs the tests on every push)                |

Raw SQL lives in `schema.sql` / `seed.sql` / `queries.sql`, so the database is
the single source of truth and the schema is easy to read and review.

## Quick start (Docker)

Prerequisites: Docker Desktop (or Docker Engine) with the Compose plugin.

```bash
# 1. Create your env file (defaults are fine for local use)
cp .env.example .env

# 2. Build and start the API + database (loads schema.sql and seed.sql)
docker compose up --build
```

The web UI is then at <http://localhost:8000>, the interactive API docs at
<http://localhost:8000/docs>, and the API is served from the same base URL.

```bash
# Check it is up (and that it can reach the database)
curl http://localhost:8000/health
# -> {"status":"ok"}
```

To start completely fresh (reload schema + sample data):

```bash
docker compose down -v && docker compose up --build
```

## Running the tests

The tests run against PostgreSQL. The easiest way is to start just the database
with Compose, then run `pytest` against a test database:

```bash
# Start Postgres only
docker compose up -d db

# Point the tests at a separate test database (auto-created on first run)
# PowerShell:
$env:TEST_DATABASE_URL = "postgresql://wiremit:wiremit@localhost:5432/wiremit_test"
# bash:
export TEST_DATABASE_URL="postgresql://wiremit:wiremit@localhost:5432/wiremit_test"

pip install -r requirements.txt
pytest -v
```

The fee unit tests (Task 2) are pure and need no database. The API tests reset
the schema and reload the sample data before each test, so they are isolated.

CI runs the exact same `pytest -v` on every push (see
`.github/workflows/ci.yml`).

## API reference

Base URL: `http://localhost:8000`

| Method | Path                            | Purpose                                              |
|--------|---------------------------------|------------------------------------------------------|
| GET    | `/`                             | The transfers web page (Web focus)                   |
| GET    | `/health`                       | `{"status":"ok"}`; 503 if the database is unreachable |
| POST   | `/transfers`                    | Create a transfer (201); 400 on invalid input        |
| GET    | `/transfers/{id}`               | One transfer; 404 if not found                       |
| PATCH  | `/transfers/{id}/cancel`        | Cancel a PENDING transfer; 409 if not PENDING        |
| GET    | `/customers`                    | List customers (used by the web page)                |
| GET    | `/customers/{id}/recipients`    | A customer's recipients; 404 if the customer is unknown |
| GET    | `/customers/{id}/transfers`     | A customer's transfers, newest first; `?status=` filter |

### Create a transfer

```bash
curl -X POST http://localhost:8000/transfers \
  -H "Content-Type: application/json" \
  -d '{"customerId": 1, "recipientId": 1, "amount": 100}'
```

```json
{
  "id": 13,
  "customerId": 1,
  "recipientId": 1,
  "amount": "100.00",
  "fee": "3.00",
  "total": "103.00",
  "status": "PENDING",
  "createdAt": "2026-12-09T12:34:56.789Z"
}
```

Validation returns **400** with a clear message, for example:

```bash
curl -X POST http://localhost:8000/transfers \
  -H "Content-Type: application/json" \
  -d '{"customerId": 1, "recipientId": 1, "amount": 5}'
# -> 400 {"error":"amount must be between 10 and 1000 USD"}
```

Checks performed: the customer exists, the recipient belongs to that customer,
and the amount is a number between 10 and 1,000 with at most two decimal places.

### Cancel a transfer

```bash
curl -X PATCH http://localhost:8000/transfers/2/cancel
# 200 with status CANCELLED, or 409 if the transfer is not PENDING,
# or 404 if it does not exist.
```

### List a customer's transfers

```bash
curl "http://localhost:8000/customers/1/transfers?status=PAID"
```

## The fee calculation (Task 2)

The original function had several bugs, all fixed in `app/fees.py`:

1. `amount * 0.3` applied **30%**, not 3% → should be `* 0.03`.
2. `fee == 2` is a comparison, not an assignment → the minimum fee was never
   applied (`fee = 2`).
3. `round(fee)` rounds to a whole dollar, dropping the cents → round to 2 dp.
4. Floats are the wrong type for money → use `Decimal` throughout.

| Amount (USD) | Fee (USD) |
|-------------:|----------:|
| 10.00        | 2.00      |
| 50.00        | 2.00      |
| 66.67        | 2.00      |
| 100.00       | 3.00      |
| 1000.00      | 30.00     |

These exact cases are covered by `tests/test_fees.py`.

## Database (Task 1)

- `schema.sql` – three tables with primary/foreign keys and constraints:
  - `customers`, `recipients` (each belongs to one customer), `transfers`.
  - `status` is constrained to `PENDING | PAID | FAILED | CANCELLED`.
  - `amount` is constrained to the 10–1,000 range and `total = amount + fee`.
  - A **composite foreign key** on `transfers (recipient_id, customer_id)` means
    the database itself guarantees a transfer's recipient belongs to its
    customer.
- `seed.sql` – 4 customers (one who never sends), 5 recipients, 12 transfers
  with a mix of statuses and dates.
- `queries.sql` – the three required queries:
  - (a) PENDING transfers older than 1 hour, with customer and recipient names;
  - (b) total amount and total fees per customer this month, highest first;
  - (c) customers who have never sent a transfer.

Run them against the running database, for example:

```bash
docker compose exec db psql -U wiremit -d wiremit -f /docker-entrypoint-initdb.d/.. # see README
# or from the host:
psql postgresql://wiremit:wiremit@localhost:5432/wiremit -f queries.sql
```

## Project structure

```
.
├── app/                 # FastAPI application
│   ├── main.py          # endpoints + validation + error handling
│   ├── models.py        # Pydantic request/response models
│   ├── repository.py    # all SQL (parameterised)
│   ├── db.py            # connection pool
│   ├── fees.py          # fee calculation (Task 2)
│   ├── config.py        # settings from environment variables
│   └── static/
│       └── index.html   # web page: create + view transfers (Web focus)
├── tests/               # pytest suite (fees + API)
├── schema.sql           # tables + constraints (Task 1)
├── seed.sql             # sample data (Task 1)
├── queries.sql          # reporting queries (Task 1)
├── Dockerfile           # API image (Task 4)
├── docker-compose.yml   # API + database (Task 4)
├── .env.example         # configuration template (Task 4)
└── .github/workflows/ci.yml  # CI (Task 4)
```

## Assumptions

- Money is in USD and stored to the cent (`NUMERIC(10,2)`).
- Fee rounding is "half up" to the nearest cent, then the USD 2.00 minimum is
  applied. (`66.67 * 3% = 2.0001` rounds to `2.00`.)
- Query (b) counts every transfer created this calendar month regardless of
  status; a note in `queries.sql` shows how to restrict it to PAID only.
- A transfer is created as `PENDING`; moving it to `PAID`/`FAILED` is out of
  scope for this version (only cancellation is in the brief).
- IDs in `seed.sql` are generated sequentially on a fresh load, which the sample
  data and tests rely on.

## What I would do next

- A `POST /transfers/{id}/pay` flow (and the state machine around it) with an
  idempotency key so a retried request can't create duplicate transfers.
- Pagination on the customer transfers list.
- Database migrations (e.g. Alembic) instead of a single `schema.sql`.
- Structured logging and a request id on every response.
- Build out the web page further (per-transfer detail view, inline validation,
  and showing the recipient name on each row).

## Presenting (Task 5)

A short script for the call, all runnable from this README:

1. `docker compose up --build` → `curl /health` shows `ok`.
2. Create a transfer (`POST /transfers`), then show it with `GET /transfers/{id}`.
3. Try an invalid one (`amount: 5`) → 400 with a clear message.
4. Cancel a PENDING transfer → 200; cancel again → 409.
5. Open <http://localhost:8000> and do the same from the web page.
6. Run the three queries in `queries.sql` and walk through the results.
7. Decision I'm proud of: the composite foreign key that makes a bad
   recipient/customer pairing impossible at the database level.
   Improvement with more time: the full pay/settlement flow with idempotency.

---

Author: Fadzai Tapiwa Tokwe
