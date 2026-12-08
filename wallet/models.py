import uuid
from django.db import models
from django.contrib.auth.models import User


# Create your models here.

class Wallet(models.Model):
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    owner = models.OneToOneField(User, related_name='wallet', on_delete=models.PROTECT)
    balance = models.DecimalField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.owner.username
