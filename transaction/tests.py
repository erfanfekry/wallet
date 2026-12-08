from decimal import Decimal
import threading
from unittest.mock import patch

from django.contrib.auth.models import User
from django.db import close_old_connections, connection
from django.test import TestCase, TransactionTestCase
from rest_framework.test import APIRequestFactory, force_authenticate

from wallet.models import Wallet
from transaction.api_views import TransferView
from transaction.models import Transaction
from transaction.services import BalanceTransfer


class BalanceTransferTests(TestCase):
    def setUp(self):
        self.sender_user = User.objects.create_user(
            username="sender", password="test-password"
        )
        self.receiver_user = User.objects.create_user(
            username="receiver", password="test-password"
        )
        self.sender_wallet = Wallet.objects.create(
            owner=self.sender_user, balance=Decimal("100.00")
        )
        self.receiver_wallet = Wallet.objects.create(
            owner=self.receiver_user, balance=Decimal("20.00")
        )

    def test_successful_transfer_updates_both_balances_and_creates_transaction(self):
        result = BalanceTransfer(
            sender=self.sender_wallet.id,
            receiver=self.receiver_wallet.id,
            amount=Decimal("35.50"),
        ).execute()

        self.sender_wallet.refresh_from_db()
        self.receiver_wallet.refresh_from_db()

        self.assertEqual(self.sender_wallet.balance, Decimal("64.50"))
        self.assertEqual(self.receiver_wallet.balance, Decimal("55.50"))
        self.assertEqual(result.sender_id, self.sender_wallet.id)
        self.assertEqual(result.receiver_id, self.receiver_wallet.id)
        self.assertEqual(result.amount, Decimal("35.50"))
        self.assertEqual(result.status, Transaction.Status.PENDING)
        self.assertEqual(Transaction.objects.count(), 1)

    def test_transfer_fails_when_sender_has_insufficient_balance(self):
        with self.assertRaisesMessage(ValueError, "Insufficient balance"):
            BalanceTransfer(
                sender=self.sender_wallet.id,
                receiver=self.receiver_wallet.id,
                amount=Decimal("100.01"),
            ).execute()

        self.sender_wallet.refresh_from_db()
        self.receiver_wallet.refresh_from_db()
        self.assertEqual(self.sender_wallet.balance, Decimal("100.00"))
        self.assertEqual(self.receiver_wallet.balance, Decimal("20.00"))
        self.assertFalse(Transaction.objects.exists())

    def test_transfer_to_same_wallet_is_rejected(self):
        with self.assertRaisesMessage(
            ValueError, "Cannot transfer to the same wallet"
        ):
            BalanceTransfer(
                sender=self.sender_wallet.id,
                receiver=self.sender_wallet.id,
                amount=Decimal("10.00"),
            ).execute()

        self.sender_wallet.refresh_from_db()
        self.assertEqual(self.sender_wallet.balance, Decimal("100.00"))
        self.assertFalse(Transaction.objects.exists())

    def test_database_changes_are_rolled_back_if_transaction_record_creation_fails(self):
        with patch(
            "transaction.services.Transaction.objects.create",
            side_effect=RuntimeError("Simulated transaction-record failure"),
        ):
            with self.assertRaisesMessage(
                RuntimeError, "Simulated transaction-record failure"
            ):
                BalanceTransfer(
                    sender=self.sender_wallet.id,
                    receiver=self.receiver_wallet.id,
                    amount=Decimal("30.00"),
                ).execute()

        self.sender_wallet.refresh_from_db()
        self.receiver_wallet.refresh_from_db()
        self.assertEqual(self.sender_wallet.balance, Decimal("100.00"))
        self.assertEqual(self.receiver_wallet.balance, Decimal("20.00"))
        self.assertFalse(Transaction.objects.exists())


class TransferAPITests(TestCase):
    def setUp(self):
        self.factory = APIRequestFactory()
        self.view = TransferView.as_view()
        self.sender_user = User.objects.create_user(
            username="api-sender", password="test-password"
        )
        self.other_user = User.objects.create_user(
            username="api-other", password="test-password"
        )
        self.sender_wallet = Wallet.objects.create(
            owner=self.sender_user, balance=Decimal("75.00")
        )
        self.receiver_wallet = Wallet.objects.create(
            owner=self.other_user, balance=Decimal("5.00")
        )

    def make_request(self, user=None, sender=None, receiver=None, amount="10.00"):
        request = self.factory.post(
            "/transfer/",
            {
                "sender": str(sender or self.sender_wallet.id),
                "receiver": str(receiver or self.receiver_wallet.id),
                "amount": amount,
            },
            format="json",
        )
        if user is not None:
            force_authenticate(request, user=user)
        return self.view(request)

    def test_api_rejects_unauthenticated_request(self):
        response = self.make_request()
        self.assertIn(response.status_code, (401, 403))
        self.assertFalse(Transaction.objects.exists())

    def test_api_rejects_sender_wallet_owned_by_another_user(self):
        response = self.make_request(
            user=self.other_user,
            sender=self.sender_wallet.id,
        )

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.data["error"], "Sender wallet not found")
        self.assertFalse(Transaction.objects.exists())

    def test_authenticated_owner_can_transfer_from_their_wallet(self):
        response = self.make_request(user=self.sender_user, amount="15.00")

        self.assertEqual(response.status_code, 201)
        self.sender_wallet.refresh_from_db()
        self.receiver_wallet.refresh_from_db()
        self.assertEqual(self.sender_wallet.balance, Decimal("60.00"))
        self.assertEqual(self.receiver_wallet.balance, Decimal("20.00"))
        self.assertEqual(Transaction.objects.count(), 1)


class ConcurrentBalanceTransferTests(TransactionTestCase):
    reset_sequences = True

    def setUp(self):
        self.sender_user = User.objects.create_user(
            username="concurrent-sender", password="test-password"
        )
        self.receiver_one_user = User.objects.create_user(
            username="concurrent-receiver-one", password="test-password"
        )
        self.receiver_two_user = User.objects.create_user(
            username="concurrent-receiver-two", password="test-password"
        )
        self.sender_wallet = Wallet.objects.create(
            owner=self.sender_user, balance=Decimal("100.00")
        )
        self.receiver_one = Wallet.objects.create(
            owner=self.receiver_one_user, balance=Decimal("0.00")
        )
        self.receiver_two = Wallet.objects.create(
            owner=self.receiver_two_user, balance=Decimal("0.00")
        )

    def test_concurrent_transfers_cannot_spend_the_same_balance_twice(self):
        if not connection.features.has_select_for_update:
            self.skipTest(
                "This test requires a database with SELECT FOR UPDATE support "
                "(for example PostgreSQL)."
            )

        barrier = threading.Barrier(2)
        outcomes = []
        outcomes_lock = threading.Lock()

        def transfer(receiver_id):
            close_old_connections()
            try:
                barrier.wait(timeout=10)
                BalanceTransfer(
                    sender=self.sender_wallet.id,
                    receiver=receiver_id,
                    amount=Decimal("80.00"),
                ).execute()
                outcome = "success"
            except ValueError as error:
                outcome = str(error)
            except Exception as error:  # surfaced in the main test thread below
                outcome = error
            finally:
                close_old_connections()

            with outcomes_lock:
                outcomes.append(outcome)

        threads = [
            threading.Thread(target=transfer, args=(self.receiver_one.id,)),
            threading.Thread(target=transfer, args=(self.receiver_one.id,)),
        ]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=20)

        self.assertTrue(all(not thread.is_alive() for thread in threads))
        unexpected_errors = [item for item in outcomes if isinstance(item, Exception)]
        self.assertEqual(unexpected_errors, [])
        self.assertEqual(outcomes.count("success"), 1)
        self.assertEqual(outcomes.count("Insufficient balance"), 1)

        self.sender_wallet.refresh_from_db()
        self.receiver_one.refresh_from_db()
        self.receiver_two.refresh_from_db()
        self.assertEqual(self.sender_wallet.balance, Decimal("20.00"))
        self.assertEqual(self.receiver_one.balance, Decimal("80.00"))
        self.assertEqual(self.receiver_two.balance, Decimal("0.00"))
        self.assertEqual(Transaction.objects.count(), 1)
