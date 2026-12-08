# Wallet & Balance Transfer

A Django application for managing user wallets and transferring funds between wallets. It provides wallet and transaction models, a browser-based payment terminal, and an authenticated Django REST Framework API.

The project includes Docker support for running the application with PostgreSQL.

## Features

- One wallet per Django user account.
- UUID-based wallet and transaction identifiers.
- Decimal-based wallet balances and transfer amounts.
- Transfers between different wallets.
- Validation for missing wallets, invalid or non-positive amounts, same-wallet transfers, and insufficient funds.
- Atomic database transactions and row-level locking during transfers.
- Login-protected browser payment terminal.
- Authenticated REST API for initiating transfers.
- Django admin interfaces for wallets and transactions.
- Automated tests for transfer logic and API behavior.
- Docker and Docker Compose support with PostgreSQL.

## Tech Stack

- Python 3.12
- Django
- Django REST Framework
- PostgreSQL
- Docker
- Docker Compose

## Project Structure

```text
wallet/
├── config/
├── transaction/
│   ├── admin.py
│   ├── api_views.py
│   ├── forms.py
│   ├── models.py
│   ├── serializers.py
│   ├── services.py
│   ├── tests.py
│   ├── urls.py
│   └── web_views.py
├── wallet/
│   ├── admin.py
│   ├── apps.py
│   └── models.py
├── .dockerignore
├── .env.example
├── .gitignore
├── Dockerfile
├── docker-compose.yml
├── manage.py
├── README.md
└── requirements.txt
```

## Data Models

### Wallet

Each wallet belongs to one Django user through a one-to-one relationship.

| Field | Description |
|---|---|
| `id` | UUID primary key |
| `owner` | Wallet owner |
| `balance` | Wallet balance |
| `created_at` | Creation timestamp |
| `updated_at` | Last-update timestamp |

### Transaction

Each transaction records a transfer between two wallets.

| Field | Description |
|---|---|
| `id` | UUID primary key |
| `sender` | Wallet from which funds are transferred |
| `receiver` | Wallet receiving the funds |
| `amount` | Transfer amount |
| `status` | `pending`, `completed`, or `failed` |
| `failure_reason` | Optional description of a failure |
| `created_at` | Transaction creation timestamp |

The `sender` and `receiver` relationships use `on_delete=models.PROTECT`, preventing deletion of a wallet referenced by a transaction.

## Balance Transfer Process

Transfers are handled by the `BalanceTransfer` service in `transaction/services.py`.

The service performs the following operations:

1. Starts an atomic database transaction.
2. Locks the sender and receiver wallet rows using `select_for_update()`.
3. Checks that both wallets exist.
4. Converts the transfer amount to `Decimal`.
5. Rejects transfers between the same wallet.
6. Rejects zero or negative amounts.
7. Checks that the sender has sufficient funds.
8. Deducts the amount from the sender's balance.
9. Adds the amount to the receiver's balance.
10. Creates a transaction record.

Atomic transactions and row-level locking help protect balance updates from partial execution and concurrent modifications.

## Getting Started

You can run the project using Docker Compose or set it up manually.

### Option 1: Run with Docker Compose

#### Prerequisites

- Docker
- Docker Compose

#### 1. Clone the repository

```bash
git clone https://github.com/erfanfekry/wallet.git
cd wallet
```

#### 2. Create the environment file

Copy the example environment file:

**Linux / macOS**

```bash
cp .env.example .env
```

**Windows PowerShell**

```powershell
Copy-Item .env.example .env
```

Review the values in `.env` and adjust them if necessary.

#### 3. Build and start the services

```bash
docker compose up --build
```

Docker Compose starts the Django application and PostgreSQL database. The application service runs database migrations before starting the development server.

#### 4. Open the application

Visit:

```text
http://localhost:8000/
```

#### 5. Create a Django superuser

In another terminal, run:

```bash
docker compose exec web python manage.py createsuperuser
```

You can then access the Django admin interface at:

```text
http://localhost:8000/admin/
```

#### Useful Docker commands

Stop the services:

```bash
docker compose down
```

Stop the services and remove the database volume:

```bash
docker compose down -v
```

**Warning:** The `-v` option deletes the PostgreSQL data volume.

Run Django tests inside the container:

```bash
docker compose exec web python manage.py test
```

View application logs:

```bash
docker compose logs -f web
```

### Option 2: Run Locally

#### Prerequisites

- Python 3.12
- PostgreSQL

#### 1. Clone the repository

```bash
git clone https://github.com/erfanfekry/wallet.git
cd wallet
```

#### 2. Create and activate a virtual environment

```bash
python -m venv .venv
```

Linux / macOS:

```bash
source .venv/bin/activate
```

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

#### 3. Install dependencies

```bash
pip install -r requirements.txt
```

#### 4. Configure environment variables

Create a `.env` file based on `.env.example` and configure the database connection and other required Django settings.

Make sure your local PostgreSQL database is running and the database credentials match your environment configuration.

#### 5. Apply migrations

```bash
python manage.py migrate
```

#### 6. Create an administrator account

```bash
python manage.py createsuperuser
```

#### 7. Start the development server

```bash
python manage.py runserver
```

Open:

```text
http://127.0.0.1:8000/
```

## URLs

The transaction application defines the following URL patterns:

| URL pattern | URL name | Description |
|---|---|---|
| `transfer/` | `transfer` | API endpoint for wallet transfers |
| `payment-terminal/` | `payment-terminal` | Browser-based payment form |

The final paths depend on the prefix used when including `transaction.urls` in the project's root URL configuration.

## REST API

### Transfer Funds

**Method:** `POST`

**Endpoint:** `transfer/`

Authentication is required. The sender wallet must belong to the authenticated user.

#### Example Request

```json
{
  "sender": "SENDER-WALLET-UUID",
  "receiver": "RECEIVER-WALLET-UUID",
  "amount": "25.50"
}
```

#### Example Response

```json
{
  "message": "Transfer completed successfully",
  "transaction_id": "TRANSACTION-UUID",
  "status": "pending",
  "amount": "25.50"
}
```

The transaction status is initially `pending`, as defined by the `Transaction` model.

### API Responses

| HTTP Status | Description |
|---|---|
| `201 Created` | Transfer processed successfully |
| `400 Bad Request` | Invalid request data or transfer validation error |
| `404 Not Found` | Sender wallet does not exist or does not belong to the authenticated user |
| `401 Unauthorized` | Authentication is missing or invalid, depending on the configured authentication classes |

## Browser Payment Terminal

The `payment-terminal/` view provides a login-protected payment form.

- The authenticated user's wallet is used as the sender.
- The receiver is selected from wallets belonging to other users.
- The transfer amount must be at least `0.01`.
- Successful transfers display a success message.
- Transfer validation errors are displayed on the form.

## Django Admin

Both models are registered with Django admin.

- **Wallet:** Displays the wallet ID, owner, balance, creation timestamp, and update timestamp.
- **Transaction:** Displays the transaction ID, sender, receiver, amount, status, and creation timestamp.

## Running Tests

Run the Django test suite locally:

```bash
python manage.py test
```

Or, when using Docker Compose:

```bash
docker compose exec web python manage.py test
```

## Environment Variables

The project includes an `.env.example` file containing the environment variable template.

Before running the project, create your local `.env` file and configure the required values.

Do not commit your actual `.env` file or expose database passwords and Django secret keys in the repository.

## Development Notes

- Use `Decimal` for monetary values to avoid floating-point precision issues.
- Use a database that supports row-level locking for reliable concurrent transfers.
- The transfer service currently creates transactions with the default `pending` status.
- The Docker Compose configuration is intended for local development. For production, configure a production-ready application server, secure secrets, HTTPS, and appropriate Django security settings.

## License

No license has been specified for this project yet.