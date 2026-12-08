from transaction.api_views import TransferView
from transaction.web_views import PaymentTerminalView

from django.urls import path

app_name='transaction'

urlpatterns = [
    path("transfer/", TransferView.as_view(), name="transfer"),
    path("payment-terminal/", PaymentTerminalView.as_view(), name="payment-terminal"
)
]