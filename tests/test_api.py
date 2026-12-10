"""API tests (Task 3).

These run against a seeded test database (see conftest.py). Seed data we rely
on: customer 1 owns recipients 1 and 2; customer 2 owns recipient 3; transfer 1
is PAID.
"""

from decimal import Decimal


def test_health_ok(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_create_transfer_valid(client):
    response = client.post(
        "/transfers",
        json={"customerId": 1, "recipientId": 1, "amount": 100},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["customerId"] == 1
    assert body["recipientId"] == 1
    assert body["status"] == "PENDING"
    assert Decimal(str(body["amount"])) == Decimal("100.00")
    assert Decimal(str(body["fee"])) == Decimal("3.00")
    assert Decimal(str(body["total"])) == Decimal("103.00")
    assert "id" in body and "createdAt" in body


def test_create_transfer_uses_minimum_fee(client):
    response = client.post(
        "/transfers",
        json={"customerId": 1, "recipientId": 1, "amount": 50},
    )
    assert response.status_code == 201
    assert Decimal(str(response.json()["fee"])) == Decimal("2.00")


def test_create_transfer_amount_too_low_is_400(client):
    response = client.post(
        "/transfers",
        json={"customerId": 1, "recipientId": 1, "amount": 5},
    )
    assert response.status_code == 400
    assert "between 10 and 1000" in response.json()["error"]


def test_create_transfer_amount_too_high_is_400(client):
    response = client.post(
        "/transfers",
        json={"customerId": 1, "recipientId": 1, "amount": 2000},
    )
    assert response.status_code == 400


def test_create_transfer_missing_field_is_400(client):
    # recipientId missing -> validation error mapped to 400.
    response = client.post("/transfers", json={"customerId": 1, "amount": 100})
    assert response.status_code == 400


def test_create_transfer_recipient_not_owned_is_400(client):
    # Recipient 3 belongs to customer 2, not customer 1.
    response = client.post(
        "/transfers",
        json={"customerId": 1, "recipientId": 3, "amount": 100},
    )
    assert response.status_code == 400
    assert "does not belong" in response.json()["error"]


def test_create_transfer_unknown_customer_is_400(client):
    response = client.post(
        "/transfers",
        json={"customerId": 9999, "recipientId": 1, "amount": 100},
    )
    assert response.status_code == 400
    assert "does not exist" in response.json()["error"]


def test_get_transfer_not_found_is_404(client):
    response = client.get("/transfers/999999")
    assert response.status_code == 404


def test_create_then_get_roundtrip(client):
    created = client.post(
        "/transfers",
        json={"customerId": 2, "recipientId": 3, "amount": 250},
    ).json()
    fetched = client.get(f"/transfers/{created['id']}")
    assert fetched.status_code == 200
    assert fetched.json() == created


def test_cancel_pending_then_conflict(client):
    created = client.post(
        "/transfers",
        json={"customerId": 1, "recipientId": 1, "amount": 100},
    ).json()

    cancelled = client.patch(f"/transfers/{created['id']}/cancel")
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "CANCELLED"

    # Cancelling again is a conflict.
    again = client.patch(f"/transfers/{created['id']}/cancel")
    assert again.status_code == 409


def test_cancel_non_pending_is_409(client):
    # Transfer 1 is PAID in the seed data.
    response = client.patch("/transfers/1/cancel")
    assert response.status_code == 409


def test_cancel_unknown_transfer_is_404(client):
    response = client.patch("/transfers/999999/cancel")
    assert response.status_code == 404


def test_list_customer_transfers_newest_first(client):
    response = client.get("/customers/1/transfers")
    assert response.status_code == 200
    rows = response.json()
    assert len(rows) >= 1
    timestamps = [r["createdAt"] for r in rows]
    assert timestamps == sorted(timestamps, reverse=True)


def test_list_customer_transfers_status_filter(client):
    response = client.get("/customers/2/transfers", params={"status": "PENDING"})
    assert response.status_code == 200
    rows = response.json()
    assert len(rows) >= 1
    assert all(r["status"] == "PENDING" for r in rows)


def test_list_customer_transfers_invalid_status_is_400(client):
    response = client.get("/customers/1/transfers", params={"status": "BOGUS"})
    assert response.status_code == 400


def test_list_unknown_customer_is_404(client):
    response = client.get("/customers/9999/transfers")
    assert response.status_code == 404


# --- Endpoints that back the web UI ---------------------------------------


def test_list_customers(client):
    response = client.get("/customers")
    assert response.status_code == 200
    rows = response.json()
    # Seed data has 4 customers.
    assert len(rows) == 4
    assert {"id", "name", "email"} <= set(rows[0].keys())
    assert rows[0]["id"] == 1


def test_list_recipients_for_customer(client):
    # Customer 1 owns recipients 1 and 2 in the seed data.
    response = client.get("/customers/1/recipients")
    assert response.status_code == 200
    rows = response.json()
    assert [r["id"] for r in rows] == [1, 2]
    assert all(r["customerId"] == 1 for r in rows)


def test_list_recipients_unknown_customer_is_404(client):
    response = client.get("/customers/9999/recipients")
    assert response.status_code == 404


def test_web_page_served_at_root(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "Wiremit" in response.text
