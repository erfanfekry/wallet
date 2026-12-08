from rest_framework import serializers


class TransferSerializer(serializers.Serializer):
    sender = serializers.UUIDField()
    receiver = serializers.UUIDField()
    amount = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        min_value=0.01
    )