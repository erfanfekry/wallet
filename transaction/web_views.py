from django.shortcuts import render
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic.edit import FormView
from django.urls import reverse_lazy
from django.contrib import messages
from wallet.models import Wallet
from .forms import TransferForm
from .services import BalanceTransfer


class PaymentTerminalView(LoginRequiredMixin, FormView):

    template_name = "transaction/payment_terminal.html"
    form_class = TransferForm
    success_url = reverse_lazy("payment-terminal")

    def form_valid(self, form):
        sender = self.request.user.wallet.id
        receiver = form.cleaned_data["receiver"].id
        amount = form.cleaned_data["amount"]

        try:
            transfer = BalanceTransfer(
                sender=sender,
                receiver=receiver,
                amount=amount
            )

            transfer.execute()

            messages.success(self.request, "Payment completed successfully!")

        except ValueError as error:
            form.add_error(None, str(error))
            return self.form_invalid(form)

        return super().form_valid(form)
