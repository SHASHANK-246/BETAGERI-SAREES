from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.db import transaction

from accounts.models import User
from sellers.models import SellerProfile


class SellerRegistrationForm(UserCreationForm):

    email = forms.EmailField(required=True)

    phone_number = forms.CharField(
        max_length=15,
        required=True
    )

    store_name = forms.CharField(max_length=150)

    description = forms.CharField(
        widget=forms.Textarea,
        required=False
    )

    city = forms.CharField(max_length=100)

    state = forms.CharField(
        max_length=100,
        initial="Karnataka"
    )

    pincode = forms.CharField(
        max_length=10,
        required=True
    )

    class Meta:
        model = User
        fields = [
            "username",
            "email",
            "phone_number",
            "password1",
            "password2",
        ]

    @transaction.atomic
    def save(self, commit=True):
        user = super().save(commit=False)

        user.role = User.Role.SELLER
        user.email = self.cleaned_data["email"]
        user.phone_number = self.cleaned_data["phone_number"]

        if commit:
            user.save()

            SellerProfile.objects.create(
                user=user,
                store_name=self.cleaned_data["store_name"],
                description=self.cleaned_data["description"],
                phone_number=self.cleaned_data["phone_number"],
                city=self.cleaned_data["city"],
                state=self.cleaned_data["state"],
                pincode=self.cleaned_data["pincode"],
                is_verified=False,
            )

        return user