from django.shortcuts import render

# Create your views here.
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from wallet.models import Wallet
from transaction.serializers import TransferSerializer
from transaction.services import BalanceTransfer

class TransferView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request):

        serializer = TransferSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST
            )

        sender = serializer.validated_data["sender"]
        receiver = serializer.validated_data["receiver"]
        amount = serializer.validated_data["amount"]

        # Ensure the sender wallet belongs to the authenticated user
        if not Wallet.objects.filter(
            id=sender,
            owner=request.user
        ).exists():
            return Response(
                {"error": "Sender wallet not found"},
                status=status.HTTP_404_NOT_FOUND
            )

        try:
            transfer = BalanceTransfer(
                sender=sender,
                receiver=receiver,
                amount=amount
            )

            result = transfer.execute()

            return Response(
                {
                    "message": "Transfer completed successfully",
                    "transaction_id": str(result.id),
                    "status": result.status,
                    "amount": str(result.amount)
                },
                status=status.HTTP_201_CREATED
            )

        except ValueError as error:
            return Response(
                {
                    "error": str(error),
                    "status": "failed"
                },
                status=status.HTTP_400_BAD_REQUEST
            )