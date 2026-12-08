from django import forms
from wallet.models import Wallet


class TransferForm(forms.Form):

    receiver = forms.ModelChoiceField(
        queryset=Wallet.objects.none(),
        label="Receiver Wallet"
    )

    amount = forms.DecimalField(
        max_digits=12,
        decimal_places=2,
        min_value=0.01
    )

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["receiver"].queryset = (
            Wallet.objects.exclude(owner=user)
        )