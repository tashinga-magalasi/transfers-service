# Wiremit Transfers Service (v1)

Python 3.12 · FastAPI · PostgreSQL 16 · Docker · GitHub Actions

## Where I focused and why
## Where I focused and why

I focused on the **backend and data layer**, with the **DevOps basics** (Docker, CI) as a second priority.

- **Database rules live in the database.** The schema has CHECK constraints for status, amount limits
  and total = amount + fee. A composite foreign key means a transfer can only point to a recipient
  that belongs to the same customer, so the API can't accidentally break that rule.
- **Money is exact.** The fee function uses `Decimal` and `NUMERIC(12,2)` instead of floats. The original
  function had five bugs (30% rate, `==` instead of `=`, rounding to whole dollars, floats, no validation).
- **Safe cancelling.** Cancel is one atomic `UPDATE ... WHERE status = 'PENDING'`, so two requests
  can't both cancel the same transfer.
- **Tests.** Unit tests cover the fee cases from the brief plus edge cases. API tests cover every endpoint,
  including invalid input.

I chose this because getting money logic right matters most in a payments service, and because
I'm most comfortable with [backend / databases: edit this to be true for you].

I did not build a web or mobile screen.

### Use of AI
I used an AI assistant to help draft the first version of this project. I then ran it locally with Docker,
tested the endpoints by hand, ran the tests, and read through the code so I can explain it.I).

## Start the service
Needs Docker with Compose.

```bash
cp .env.example .env        # then change POSTGRES_PASSWORD
docker compose up --build
```
The API is at http://localhost:8000 (interactive docs at `/docs`). The database starts first, loads
`schema.sql` then `seed.sql` automatically, and the API waits until it is healthy.
To reload the sample data from scratch: `docker compose down -v && docker compose up --build`.

Try it:
```bash
curl localhost:8000/health
curl -X POST localhost:8000/transfers -H 'content-type: application/json' \
     -d '{"customerId":1,"recipientId":1,"amount":100}'          # 201, fee 3.00, total 103.00
curl -X POST localhost:8000/transfers -H 'content-type: application/json' \
     -d '{"customerId":1,"recipientId":1,"amount":5}'            # 400
curl -X PATCH localhost:8000/transfers/2/cancel                   # 200 (409 if not PENDING)
curl 'localhost:8000/customers/1/transfers?status=PENDING'
```

## Run the tests
The API tests need a database with `schema.sql` loaded (the compose database works).
```bash
docker compose up -d db
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
set -a; source .env; set +a            # POSTGRES_* variables (POSTGRES_HOST=localhost)
pytest -v
```
Tests create their own customers/recipients and delete them afterwards. `tests/test_fees.py` needs no database.
CI (`.github/workflows/ci.yml`) runs the same thing on every push using a Postgres service container.

## SQL queries
`queries.sql` holds the three queries. Run them with:
`docker compose exec db psql -U wiremit -d wiremit -f /dev/stdin < queries.sql`

## Task 2: what was wrong with the fee function
1. Rate was `0.3` (30%), not `0.03` (3%).
2. `fee == 2` is a comparison, not an assignment, so the USD 2.00 minimum never applied.
3. `round(fee)` rounds to whole dollars; fees need cents.
4. Floats are inexact for money; I use `Decimal` and round half-up to 2 places.
5. No input validation; bad input now raises `ValueError`.

## Assumptions
- Money is returned as strings (`"103.00"`) to avoid float rounding on the client.
- Invalid input (bad body, unknown customer, recipient not owned by customer, amount out of range) returns **400**
  with `{"error": ...}`. Unknown ids on GET/cancel return 404.
- `amount` may have at most 2 decimal places; range 10–1000 inclusive.
- Query (b) counts only PENDING and PAID transfers; FAILED/CANCELLED did not move money.
- `?status=` is case-insensitive; an unknown value returns 400. Listing for an unknown customer returns 404.
- Sample-data dates are relative to `now()`, so queries show data whenever the seed is loaded.
  (Early in a month, "this month" results in query (b) may be sparse.)
- The database is the single source of truth for status values and amount limits (CHECK constraints),
  and the API validates first to give clear error messages.

## Not done / what I would do next
- No authentication, and no endpoint to create customers or recipients (only seeded data).
- A connection pool (e.g. `psycopg_pool`) instead of one connection per request.
- Database migrations (Alembic) instead of init scripts that only run on a fresh volume.
- A way to move PENDING transfers to PAID/FAILED (payment provider integration), plus idempotency keys on `POST /transfers`.
- Pagination on the customer transfers list; structured logging; a lint step in CI.
