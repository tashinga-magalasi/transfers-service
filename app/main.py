from decimal import Decimal
from typing import Annotated, Optional

import psycopg
from fastapi import Depends, FastAPI, Path, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from psycopg.rows import dict_row
from pydantic import BaseModel, Field, StrictInt

from app.config import build_dsn
from app.fees import calculate_fee

MIN_AMOUNT = Decimal("10")
MAX_AMOUNT = Decimal("1000")
STATUSES = {"PENDING", "PAID", "FAILED", "CANCELLED"}
BIGINT_MAX = 9223372036854775807

app = FastAPI(title="Wiremit Transfers Service")

IdPath = Annotated[int, Path(ge=1, le=BIGINT_MAX)]


class ApiError(Exception):
    def __init__(self, status_code: int, message: str):
        self.status_code = status_code
        self.message = message


@app.exception_handler(ApiError)
async def api_error_handler(_: Request, exc: ApiError):
    return JSONResponse(status_code=exc.status_code, content={"error": exc.message})


@app.exception_handler(RequestValidationError)
async def validation_handler(_: Request, exc: RequestValidationError):
    details = [
        {"field": ".".join(str(p) for p in e["loc"] if p != "body"), "message": e["msg"]}
        for e in exc.errors()
    ]
    return JSONResponse(status_code=400, content={"error": "Invalid input", "details": details})


def db():
    # `with` commits on success, rolls back on error, and always closes the connection.
    with psycopg.connect(build_dsn(), row_factory=dict_row) as conn:
        yield conn


Conn = Annotated[psycopg.Connection, Depends(db)]


class TransferIn(BaseModel):
    customerId: StrictInt = Field(ge=1, le=BIGINT_MAX)
    recipientId: StrictInt = Field(ge=1, le=BIGINT_MAX)
    amount: Decimal = Field(decimal_places=2, allow_inf_nan=False)


COLUMNS = "id, customer_id, recipient_id, amount, fee, total, status, created_at"


def transfer_out(row: dict) -> dict:
    # Money is returned as strings ("103.00") so clients never see float rounding.
    return {
        "id": row["id"],
        "customerId": row["customer_id"],
        "recipientId": row["recipient_id"],
        "amount": f"{row['amount']:.2f}",
        "fee": f"{row['fee']:.2f}",
        "total": f"{row['total']:.2f}",
        "status": row["status"],
        "createdAt": row["created_at"].isoformat(),
    }


@app.get("/health")
def health():
    try:
        with psycopg.connect(build_dsn()) as conn:
            conn.execute("SELECT 1")
    except psycopg.Error:
        return JSONResponse(status_code=503, content={"status": "error", "detail": "database unreachable"})
    return {"status": "ok"}


@app.post("/transfers", status_code=201)
def create_transfer(body: TransferIn, conn: Conn):
    if not (MIN_AMOUNT <= body.amount <= MAX_AMOUNT):
        raise ApiError(400, "amount must be between 10 and 1000 USD")

    if not conn.execute("SELECT 1 FROM customers WHERE id = %s", (body.customerId,)).fetchone():
        raise ApiError(400, f"customer {body.customerId} does not exist")

    if not conn.execute(
        "SELECT 1 FROM recipients WHERE id = %s AND customer_id = %s",
        (body.recipientId, body.customerId),
    ).fetchone():
        raise ApiError(400, f"recipient {body.recipientId} does not exist or does not belong to customer {body.customerId}")

    fee = calculate_fee(body.amount)
    total = body.amount + fee
    row = conn.execute(
        f"""INSERT INTO transfers (customer_id, recipient_id, amount, fee, total, status)
            VALUES (%s, %s, %s, %s, %s, 'PENDING') RETURNING {COLUMNS}""",
        (body.customerId, body.recipientId, body.amount, fee, total),
    ).fetchone()
    return JSONResponse(status_code=201, content=transfer_out(row))


@app.get("/transfers/{transfer_id}")
def get_transfer(transfer_id: IdPath, conn: Conn):
    row = conn.execute(f"SELECT {COLUMNS} FROM transfers WHERE id = %s", (transfer_id,)).fetchone()
    if not row:
        raise ApiError(404, f"transfer {transfer_id} not found")
    return transfer_out(row)


@app.patch("/transfers/{transfer_id}/cancel")
def cancel_transfer(transfer_id: IdPath, conn: Conn):
    # Single atomic UPDATE: two simultaneous cancels cannot both succeed.
    row = conn.execute(
        f"UPDATE transfers SET status = 'CANCELLED' WHERE id = %s AND status = 'PENDING' RETURNING {COLUMNS}",
        (transfer_id,),
    ).fetchone()
    if row:
        return transfer_out(row)

    current = conn.execute("SELECT status FROM transfers WHERE id = %s", (transfer_id,)).fetchone()
    if not current:
        raise ApiError(404, f"transfer {transfer_id} not found")
    raise ApiError(409, f"only PENDING transfers can be cancelled; this one is {current['status']}")


@app.get("/customers/{customer_id}/transfers")
def list_customer_transfers(customer_id: IdPath, conn: Conn, status: Optional[str] = Query(default=None)):
    if status is not None and status.upper() not in STATUSES:
        raise ApiError(400, f"status must be one of {sorted(STATUSES)}")
    if not conn.execute("SELECT 1 FROM customers WHERE id = %s", (customer_id,)).fetchone():
        raise ApiError(404, f"customer {customer_id} not found")

    sql = f"SELECT {COLUMNS} FROM transfers WHERE customer_id = %s"
    params: list = [customer_id]
    if status is not None:
        sql += " AND status = %s"
        params.append(status.upper())
    sql += " ORDER BY created_at DESC, id DESC"
    return [transfer_out(r) for r in conn.execute(sql, params).fetchall()]
