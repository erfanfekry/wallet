# Wallet & Balance Transfer

A Django application for managing user wallets and transferring funds between wallets. It provides wallet and transaction models, a browser-based payment terminal, and an authenticated Django REST Framework API.

## Features

- One wallet per Django user account.
- UUID-based wallet and transaction identifiers.
- Decimal-based wallet balances and transfer amounts.
- Transfers between different wallets.
- Validation for missing wallets, invalid or non-positive amounts, transfers to the same wallet, and insufficient funds.
- Atomic database transactions and row-level locking during transfers.
- Login-protected browser payment terminal.
- Authenticated REST API for initiating transfers.
- Django admin interfaces for wallets and transactions.

## Application structure

```text
wallet/
    admin.py
    apps.py
    models.py

transaction/
    admin.py
    api_views.py
    apps.py
    forms.py
    models.py
    serializers.py
    services.py
    urls.py
    web_views.py
    tests.py
```

## Data models

### Wallet

Each wallet belongs to one Django user through a one-to-one relationship.

| Field | Description |
| --- | --- |
| `id` | UUID primary key |
| `owner` | Wallet owner |
| `balance` | Wallet balance |
| `created_at` | Creation timestamp |
| `updated_at` | Last-update timestamp |

### Transaction

Each transaction records a transfer between two wallets.

| Field | Description |
| --- | --- |
| `id` | UUID primary key |
| `sender` | Wallet from which funds are transferred |
| `receiver` | Wallet receiving the funds |
| `amount` | Transfer amount |
| `status` | `pending`, `completed`, or `failed`; defaults to `pending` |
| `failure_reason` | Optional description of a failure |
| `created_at` | Transaction creation timestamp |

The `sender` and `receiver` relationships use `on_delete=models.PROTECT`, preventing deletion of a wallet referenced by a transaction.

## Balance transfer process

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

Atomic transactions and row-level locking protect balance updates from partial execution and concurrent modifications.

## Requirements

- Python
- Django
- Django REST Framework

## Installation and setup

1. Clone the repository:

   ```bash
   git clone https://github.com/erfanfekry/wallet.git
   cd wallet
   ```

2. Create and activate a virtual environment:

   ```bash
   python -m venv .venv
   ```

   Linux and macOS:

   ```bash
   source .venv/bin/activate
   ```

   Windows PowerShell:

   ```powershell
   .venv\Scripts\Activate.ps1
   ```

3. Install dependencies:

   ```bash
   pip install Django djangorestframework
   ```

   If a `requirements.txt` file is available, install the project dependencies with:

   ```bash
   pip install -r requirements.txt
   ```

4. Add `wallet` and `transaction` to `INSTALLED_APPS` in the Django settings.

5. Include the transaction URL configuration in the project's root `urls.py`.

6. Configure the database and Django REST Framework authentication settings.

7. Create and apply database migrations:

   ```bash
   python manage.py makemigrations
   python manage.py migrate
   ```

8. Create an administrator account:

   ```bash
   python manage.py createsuperuser
   ```

9. Start the development server:

   ```bash
   python manage.py runserver
   ```

Open `http://127.0.0.1:8000/` in a browser. The available application paths depend on the URL prefix configured in the project's root URL configuration.

## URLs

The transaction application defines the following URL patterns:

| URL pattern | URL name | Description |
| --- | --- | --- |
| `transfer/` | `transfer` | API endpoint for wallet transfers |
| `payment-terminal/` | `payment-terminal` | Browser-based payment form |

The final paths depend on the prefix used when including `transaction.urls` in the project's root URL configuration.

## REST API

### Transfer funds

**Method:** `POST`

**URL pattern:** `transfer/`

Authentication is required. The sender wallet must belong to the authenticated user.

Example request:

```json
{
  "sender": "SENDER-WALLET-UUID",
  "receiver": "RECEIVER-WALLET-UUID",
  "amount": "25.50"
}
```

Example response:

```json
{
  "message": "Transfer completed successfully",
  "transaction_id": "TRANSACTION-UUID",
  "status": "pending",
  "amount": "25.50"
}
```

The transaction status is initially `pending`, as defined by the `Transaction` model.

### API responses

| HTTP status | Description |
| --- | --- |
| `201 Created` | Transfer processed successfully |
| `400 Bad Request` | Invalid request data or transfer validation error |
| `404 Not Found` | Sender wallet does not exist or does not belong to the authenticated user |
| `401 Unauthorized` | Authentication is missing or invalid, depending on the configured authentication classes |

## Browser payment terminal

The `payment-terminal/` view provides a login-protected payment form.

- The authenticated user's wallet is used as the sender.
- The receiver is selected from wallets belonging to other users.
- The transfer amount must be at least `0.01`.
- Successful transfers display a success message.
- Transfer validation errors are displayed on the form.

The view uses the following template:

```text
templates/transaction/payment_terminal.html
```

## Django admin

Both models are registered with Django admin.

- **Wallet:** displays the wallet ID, owner, balance, creation timestamp, and update timestamp.
- **Transaction:** displays the transaction ID, sender, receiver, amount, status, and creation timestamp.

## Tests

Run the Django test suite with:

```bash
python manage.py test
```

## Development notes

- Define the `Wallet.balance` field with explicit `max_digits` and `decimal_places` arguments in `wallet/models.py`.
- The transaction model supports `pending`, `completed`, and `failed` statuses. The transfer service currently creates transactions with the default `pending` status.
- Add automated tests for successful transfers, insufficient balances, invalid amounts, missing wallets, same-wallet transfers, API authentication, sender ownership, transaction statuses, and concurrent transfers.
- Use a database that supports row-level locking for production transfer workloads.

# Wallet & Balance Transfer

A Django application for managing user wallets and transferring funds between wallets. It provides wallet and transaction models, a browser-based payment terminal, and an authenticated Django REST Framework API.

## Features

- One wallet per Django user account.
- UUID-based wallet and transaction identifiers.
- Decimal-based wallet balances and transfer amounts.
- Transfers between different wallets.
- Validation for missing wallets, invalid or non-positive amounts, transfers to the same wallet, and insufficient funds.
- Atomic database transactions and row-level locking during transfers.
- Login-protected browser payment terminal.
- Authenticated REST API for initiating transfers.
- Django admin interfaces for wallets and transactions.

## Application structure

```text
wallet/
    admin.py
    apps.py
    models.py

transaction/
    admin.py
    api_views.py
    apps.py
    forms.py
    models.py
    serializers.py
    services.py
    urls.py
    web_views.py
    tests.py
```

## Data models

### Wallet

Each wallet belongs to one Django user through a one-to-one relationship.

| Field | Description |
| --- | --- |
| `id` | UUID primary key |
| `owner` | Wallet owner |
| `balance` | Wallet balance |
| `created_at` | Creation timestamp |
| `updated_at` | Last-update timestamp |

### Transaction

Each transaction records a transfer between two wallets.

| Field | Description |
| --- | --- |
| `id` | UUID primary key |
| `sender` | Wallet from which funds are transferred |
| `receiver` | Wallet receiving the funds |
| `amount` | Transfer amount |
| `status` | `pending`, `completed`, or `failed`; defaults to `pending` |
| `failure_reason` | Optional description of a failure |
| `created_at` | Transaction creation timestamp |

The `sender` and `receiver` relationships use `on_delete=models.PROTECT`, preventing deletion of a wallet referenced by a transaction.

## Balance transfer process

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

Atomic transactions and row-level locking protect balance updates from partial execution and concurrent modifications.

## Requirements

- Python
- Django
- Django REST Framework

## Installation and setup

1. Clone the repository:

   ```bash
   git clone https://github.com/erfanfekry/wallet.git
   cd wallet
   ```

2. Create and activate a virtual environment:

   ```bash
   python -m venv .venv
   ```

   Linux and macOS:

   ```bash
   source .venv/bin/activate
   ```

   Windows PowerShell:

   ```powershell
   .venv\Scripts\Activate.ps1
   ```

3. Install dependencies:

   ```bash
   pip install Django djangorestframework
   ```

   If a `requirements.txt` file is available, install the project dependencies with:

   ```bash
   pip install -r requirements.txt
   ```

4. Add `wallet` and `transaction` to `INSTALLED_APPS` in the Django settings.

5. Include the transaction URL configuration in the project's root `urls.py`.

6. Configure the database and Django REST Framework authentication settings.

7. Create and apply database migrations:

   ```bash
   python manage.py makemigrations
   python manage.py migrate
   ```

8. Create an administrator account:

   ```bash
   python manage.py createsuperuser
   ```

9. Start the development server:

   ```bash
   python manage.py runserver
   ```

Open `http://127.0.0.1:8000/` in a browser. The available application paths depend on the URL prefix configured in the project's root URL configuration.

## URLs

The transaction application defines the following URL patterns:

| URL pattern | URL name | Description |
| --- | --- | --- |
| `transfer/` | `transfer` | API endpoint for wallet transfers |
| `payment-terminal/` | `payment-terminal` | Browser-based payment form |

The final paths depend on the prefix used when including `transaction.urls` in the project's root URL configuration.

## REST API

### Transfer funds

**Method:** `POST`

**URL pattern:** `transfer/`

Authentication is required. The sender wallet must belong to the authenticated user.

Example request:

```json
{
  "sender": "SENDER-WALLET-UUID",
  "receiver": "RECEIVER-WALLET-UUID",
  "amount": "25.50"
}
```

Example response:

```json
{
  "message": "Transfer completed successfully",
  "transaction_id": "TRANSACTION-UUID",
  "status": "pending",
  "amount": "25.50"
}
```

The transaction status is initially `pending`, as defined by the `Transaction` model.

### API responses

| HTTP status | Description |
| --- | --- |
| `201 Created` | Transfer processed successfully |
| `400 Bad Request` | Invalid request data or transfer validation error |
| `404 Not Found` | Sender wallet does not exist or does not belong to the authenticated user |
| `401 Unauthorized` | Authentication is missing or invalid, depending on the configured authentication classes |

## Browser payment terminal

The `payment-terminal/` view provides a login-protected payment form.

- The authenticated user's wallet is used as the sender.
- The receiver is selected from wallets belonging to other users.
- The transfer amount must be at least `0.01`.
- Successful transfers display a success message.
- Transfer validation errors are displayed on the form.

The view uses the following template:

```text
templates/transaction/payment_terminal.html
```

## Django admin

Both models are registered with Django admin.

- **Wallet:** displays the wallet ID, owner, balance, creation timestamp, and update timestamp.
- **Transaction:** displays the transaction ID, sender, receiver, amount, status, and creation timestamp.

## Tests

Run the Django test suite with:

```bash
python manage.py test
```

## Development notes

- Define the `Wallet.balance` field with explicit `max_digits` and `decimal_places` arguments in `wallet/models.py`.
- The transaction model supports `pending`, `completed`, and `failed` statuses. The transfer service currently creates transactions with the default `pending` status.
- Add automated tests for successful transfers, insufficient balances, invalid amounts, missing wallets, same-wallet transfers, API authentication, sender ownership, transaction statuses, and concurrent transfers.
- Use a database that supports row-level locking for production transfer workloads.