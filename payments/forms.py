
from django import forms
from .models import Payment


class MockPaymentForm(forms.Form):

    payment_method = forms.ChoiceField(
        choices=Payment.PaymentMethod.choices,
        widget=forms.RadioSelect,
        required=True
    )

    payment_result = forms.ChoiceField(
        choices=[
            ("SUCCESS", "Simulate Successful Payment"),
            ("FAILED", "Simulate Failed Payment"),
        ],
        widget=forms.RadioSelect,
        required=True
    )
