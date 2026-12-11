from django import forms


class CheckoutForm(forms.Form):

    full_name = forms.CharField(
        max_length=150,
        label="Full Name"
    )

    phone_number = forms.CharField(
        max_length=15,
        label="Mobile Number"
    )

    email = forms.EmailField(
        label="Email Address"
    )

    address_line_1 = forms.CharField(
        max_length=255,
        label="House No. / Street Address"
    )

    address_line_2 = forms.CharField(
        max_length=255,
        required=False,
        label="Landmark (Optional)"
    )

    city = forms.CharField(
        max_length=100,
        label="City"
    )

    state = forms.CharField(
        max_length=100,
        label="State"
    )

    pincode = forms.CharField(
        max_length=10,
        label="PIN Code"
    )