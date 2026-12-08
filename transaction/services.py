
from django.db import transaction
from wallet.models import Wallet
from transaction.models import Transaction
from decimal import Decimal, InvalidOperation

class BalanceTransfer:

    def __init__(self, sender, receiver, amount):
        self.sender = sender
        self.receiver = receiver
        self.amount = amount

    @transaction.atomic
    def execute(self):

        wallets = Wallet.objects.select_for_update().in_bulk(
            [self.sender, self.receiver]
        )

        sender_wallet = wallets.get(self.sender)
        receiver_wallet = wallets.get(self.receiver)

        if not sender_wallet or not receiver_wallet:
            raise ValueError("Wallet not found")

        try:
            self.amount = Decimal(str(self.amount))
        except InvalidOperation:
            raise ValueError("Invalid amount")

        if sender_wallet.id == receiver_wallet.id:
            raise ValueError("Cannot transfer to the same wallet")

        if self.amount <= 0:
            raise ValueError("Amount must be positive")

        if sender_wallet.balance < self.amount:
            raise ValueError("Insufficient balance")

        sender_wallet.balance -= self.amount
        receiver_wallet.balance += self.amount

        sender_wallet.save(update_fields=["balance"])
        receiver_wallet.save(update_fields=["balance"])

        return Transaction.objects.create(
            sender=sender_wallet,
            receiver=receiver_wallet,
            amount=self.amount
        )
