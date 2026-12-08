import uuid

import psycopg
import pytest
from fastapi.testclient import TestClient
from psycopg.rows import dict_row

from app.config import build_dsn
from app.main import app


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def world():
    """Two customers; each has one recipient. Cleaned up afterwards, so safe on a dev database."""
    tag = uuid.uuid4().hex[:8]
    with psycopg.connect(build_dsn(), row_factory=dict_row) as conn:
        ids = {}
        for key in ("a", "b"):
            ids[f"customer_{key}"] = conn.execute(
                "INSERT INTO customers (full_name, email) VALUES (%s, %s) RETURNING id",
                (f"Test {key}", f"test-{key}-{tag}@example.com"),
            ).fetchone()["id"]
            ids[f"recipient_{key}"] = conn.execute(
                "INSERT INTO recipients (customer_id, full_name, account_number) VALUES (%s, %s, %s) RETURNING id",
                (ids[f"customer_{key}"], f"Recipient {key}", "ZW-TEST"),
            ).fetchone()["id"]
    yield ids
    customer_ids = [ids["customer_a"], ids["customer_b"]]
    with psycopg.connect(build_dsn()) as conn:
        conn.execute("DELETE FROM transfers  WHERE customer_id = ANY(%s)", (customer_ids,))
        conn.execute("DELETE FROM recipients WHERE customer_id = ANY(%s)", (customer_ids,))
        conn.execute("DELETE FROM customers  WHERE id = ANY(%s)", (customer_ids,))
