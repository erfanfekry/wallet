from django.db import models
import uuid
from wallet.models import Wallet
# Create your models here.


class Transaction(models.Model):

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        COMPLETED = "completed", "Completed"
        FAILED = "failed", "Failed"

    id = models.UUIDField(
            primary_key=True,
            default=uuid.uuid4,
            editable=False
        )

    sender = models.ForeignKey(
        Wallet,
        on_delete=models.PROTECT,
        related_name="sent_transactions"
    )

    receiver = models.ForeignKey(
        Wallet,
        on_delete=models.PROTECT,
        related_name="received_transactions"
    )

    amount = models.DecimalField(max_digits=12, decimal_places=2)

    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.PENDING
    )

    failure_reason = models.TextField(
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)