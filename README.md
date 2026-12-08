# Transfers Service API

A RESTful money transfer backend built with **Python, FastAPI and PostgreSQL**. The service allows customers to initiate transfers, calculate transaction fees, view transfer history and cancel pending transfers.

This project was developed as part of the Wiremit Graduate Trainee Practical Assessment.

## 1. Technologies Used

- **Python 3.12** – Backend programming language
- **FastAPI** – REST API framework
- **PostgreSQL 16** – Relational database
- **Docker & Docker Compose** – Application and database containerisation
- **Pytest** – Automated testing
- **Git & GitHub** – Version control
- **GitHub Actions** – Continuous Integration

## 2. Key Features

- Create money transfers between customers and their registered recipients.
- Automatically calculate transaction fees.
- Validate transfer amounts and customer ownership.
- Retrieve customer transfer history.
- Filter transfers by status.
- Cancel pending transfers.
- Prevent cancellation of transfers that are no longer pending.
- Enforce data integrity through database constraints.
- Automated API and business-logic tests.

## 3. Transfer Fee Calculation

The service calculates a transaction fee using the following rules:

- Fee rate: 3% of the transfer amount.
- Minimum fee: $2.00.
- Fees are rounded to two decimal places using half-up rounding.
- Transfer amounts must be between $10 and $1,000 USD.
- Amounts may contain a maximum of two decimal places.

**Formula:**

`Fee = Maximum of ($2.00, 3% of transfer amount)`

`Total = Transfer Amount + Fee`

**Example:**

| Description | Amount |
|---|---:|
| Transfer amount | $100.00 |
| Transaction fee (3%) | $3.00 |
| Total | $103.00 |

The application uses Python's Decimal type and PostgreSQL NUMERIC fields to support accurate financial calculations.

## 4. Project Structure

```text
transfers-service/
│
├── app/                     # Application source code
│
├── tests/                   # Automated tests
│
├── .github/
│   └── workflows/           # GitHub Actions CI workflow
│
├── .env.example             # Environment variable template
├── .gitignore               # Git ignored files
├── Dockerfile               # Application Docker configuration
├── docker-compose.yml       # Application and database services
├── schema.sql               # Database schema and constraints
├── seed.sql                 # Initial sample data
├── queries.sql              # SQL reporting queries
├── pytest.ini               # Pytest configuration
├── requirements.txt         # Application dependencies
├── requirements-dev.txt     # Development and testing dependencies
└── README.md
```

## 5. Getting Started

### Prerequisites

Install the following:

- Python 3.12
- Docker Desktop
- Git

### Step 1: Clone the repository

```bash
git clone https://github.com/tashinga-magalasi/transfers-service.git
```

Navigate into the project:

```bash
cd transfers-service
```

### Step 2: Configure environment variables

Copy the example environment file:

**Windows PowerShell:**

```powershell
Copy-Item .env.example .env
```

Open `.env` and configure the PostgreSQL password and other required environment variables.

Do not commit your actual `.env` file to GitHub.

### Step 3: Start the application

Run:

```bash
docker compose up --build
```

Docker Compose starts the application and PostgreSQL database.

The database is initialised using the schema and seed files when a fresh database volume is created.

### Step 4: Access the API

Once the application has started, access:

| Resource | URL |
|---|---|
| API base URL | http://localhost:8000 |
| Interactive API documentation | http://localhost:8000/docs |
| Alternative API documentation | http://localhost:8000/redoc |
| Health check | http://localhost:8000/health |

The interactive Swagger documentation allows API endpoints to be tested directly from a browser.

## 6. API Endpoints

### Health Check

**GET** `/health`

Checks whether the API is running.

### Create a Transfer

**POST** `/transfers`

Creates a new transfer.

Example request:

```json
{
  "customerId": 1,
  "recipientId": 1,
  "amount": 100
}
```

Example successful response:

```json
{
  "id": 13,
  "customerId": 1,
  "recipientId": 1,
  "amount": "100.00",
  "fee": "3.00",
  "total": "103.00",
  "status": "PENDING"
}
```

### Cancel a Transfer

**PATCH** `/transfers/{id}/cancel`

Example:

```http
PATCH /transfers/2/cancel
```

A pending transfer can be cancelled. A transfer that is no longer pending cannot be cancelled.

### Get Customer Transfers

**GET** `/customers/{customerId}/transfers`

Example:

```http
GET /customers/1/transfers
```

Filter transfers by status:

```http
GET /customers/1/transfers?status=PENDING
```

Supported statuses include:

- PENDING
- PAID
- FAILED
- CANCELLED

## 7. Validation and Error Handling

The API validates incoming requests