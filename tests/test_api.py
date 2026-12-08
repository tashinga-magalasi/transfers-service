import pytest


def make_transfer(client, w, amount=100):
    return client.post(
        "/transfers",
        json={"customerId": w["customer_a"], "recipientId": w["recipient_a"], "amount": amount},
    )


def test_health_ok(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_health_errors_when_db_unreachable(client, monkeypatch):
    monkeypatch.setenv("POSTGRES_PORT", "1")
    r = client.get("/health")
    assert r.status_code == 503
    assert r.json()["status"] == "error"


def test_create_transfer(client, world):
    r = make_transfer(client, world, 100)
    assert r.status_code == 201
    body = r.json()
    assert body["status"] == "PENDING"
    assert (body["amount"], body["fee"], body["total"]) == ("100.00", "3.00", "103.00")


def test_create_transfer_minimum_fee(client, world):
    body = make_transfer(client, world, 50).json()
    assert (body["fee"], body["total"]) == ("2.00", "52.00")


@pytest.mark.parametrize(
    "amount",
    [9.99, 1000.01, 0, -50, "abc", None, 10.123],
)
def test_invalid_amount_is_400(client, world, amount):
    r = make_transfer(client, world, amount)
    assert r.status_code == 400
    assert "error" in r.json()


def test_boundary_amounts_accepted(client, world):
    assert make_transfer(client, world, 10).status_code == 201
    assert make_transfer(client, world, 1000).status_code == 201


def test_missing_fields_is_400(client, world):
    r = client.post("/transfers", json={"customerId": world["customer_a"]})
    assert r.status_code == 400


def test_unknown_customer_is_400(client, world):
    r = client.post("/transfers", json={"customerId": 999999999, "recipientId": world["recipient_a"], "amount": 50})
    assert r.status_code == 400
    assert "does not exist" in r.json()["error"]


def test_recipient_of_another_customer_is_400(client, world):
    r = client.post(
        "/transfers",
        json={"customerId": world["customer_a"], "recipientId": world["recipient_b"], "amount": 50},
    )
    assert r.status_code == 400
    assert "belong" in r.json()["error"]


def test_get_transfer(client, world):
    created = make_transfer(client, world).json()
    r = client.get(f"/transfers/{created['id']}")
    assert r.status_code == 200
    assert r.json() == created


def test_get_transfer_404(client):
    assert client.get("/transfers/999999999").status_code == 404


def test_cancel_pending_then_conflict(client, world):
    tid = make_transfer(client, world).json()["id"]
    first = client.patch(f"/transfers/{tid}/cancel")
    assert first.status_code == 200
    assert first.json()["status"] == "CANCELLED"
    assert client.patch(f"/transfers/{tid}/cancel").status_code == 409


def test_cancel_404(client):
    assert client.patch("/transfers/999999999/cancel").status_code == 404


def test_list_newest_first_and_status_filter(client, world):
    first = make_transfer(client, world, 20).json()["id"]
    second = make_transfer(client, world, 30).json()["id"]
    client.patch(f"/transfers/{first}/cancel")

    everything = client.get(f"/customers/{world['customer_a']}/transfers").json()
    assert [t["id"] for t in everything] == [second, first]

    pending = client.get(f"/customers/{world['customer_a']}/transfers", params={"status": "PENDING"}).json()
    assert [t["id"] for t in pending] == [second]


def test_list_invalid_status_400_and_unknown_customer_404(client, world):
    assert client.get(f"/customers/{world['customer_a']}/transfers", params={"status": "NOPE"}).status_code == 400
    assert client.get("/customers/999999999/transfers").status_code == 404
