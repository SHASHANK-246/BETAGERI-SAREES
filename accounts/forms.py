
from django import forms
from django.contrib.auth.forms import UserCreationForm

from .models import User, CustomerAddress


# Customer Registration Form
class CustomerRegistrationForm(UserCreationForm):

    email = forms.EmailField(required=True)

    phone_number = forms.CharField(
        max_length=15,
        required=True
    )

    class Meta:
        model = User
        fields = [
            "username",
            "email",
            "phone_number"
        ]

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = "CUSTOMER"

        if commit:
            user.save()

        return user


# Customer Address Form
class CustomerAddressForm(forms.ModelForm):

    class Meta:
        model = CustomerAddress

        fields = [
            "full_name",
            "phone_number",
            "address_line",
            "city",
            "state",
            "pincode",
            "landmark",
            "is_default",
        ]

        widgets = {
            "full_name": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Enter full name"
            }),

            "phone_number": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Enter phone number"
            }),

            "address_line": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "House number, street, area"
            }),

            "city": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Enter city"
            }),

            "state": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Enter state"
            }),

            "pincode": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Enter PIN code"
            }),

            "landmark": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Nearby landmark (optional)"
            }),
        }



class CustomerProfileForm(forms.ModelForm):

    class Meta:
        model = User

        fields = [
            "first_name",
            "last_name",
            "email",
            "phone_number",
        ]

        widgets = {
            "first_name": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Enter first name"
            }),

            "last_name": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Enter last name"
            }),

            "email": forms.EmailInput(attrs={
                "class": "form-control",
                "placeholder": "Enter email"
            }),

            "phone_number": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Enter phone number"
            }),
        }
