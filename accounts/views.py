from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST

from .models import CustomerAddress
from .forms import (
    CustomerRegistrationForm,
    CustomerAddressForm,
    CustomerProfileForm,
)

from django.shortcuts import render,redirect
from django.contrib.auth.views import LoginView
from django.urls import reverse
from django.contrib import messages
from .forms import CustomerRegistrationForm

from accounts.decorators import role_required





class RoleBasedLoginView(LoginView):
    template_name = "accounts/login.html"

    def get_success_url(self):
        role = self.request.user.role

        if role == "CUSTOMER":
            return reverse("customer_dashboard")

        elif role == "SELLER":
            return reverse("seller_dashboard")

        elif role == "ADMIN":
            return reverse("admin_dashboard")

        return reverse("home")


@role_required("CUSTOMER")
def customer_dashboard(request):
    return render(request, "accounts/customer_dashboard.html")

def customer_register(request):

    if request.method == "POST":

        form = CustomerRegistrationForm(request.POST)

        if form.is_valid():

            form.save()

            messages.success(
                request,
                "Your account has been created successfully! Please log in."
            )

            return redirect("login")

    else:
        form = CustomerRegistrationForm()

    return render(
        request,
        "accounts/register.html",
        {"form": form}
    )


# View all customer addresses
@role_required("CUSTOMER")
def address_list(request):

    addresses = CustomerAddress.objects.filter(
        customer=request.user
    ).order_by("-is_default", "-created_at")

    return render(
        request,
        "accounts/address_list.html",
        {"addresses": addresses}
    )


# Add new address
@role_required("CUSTOMER")
def add_address(request):

    if request.method == "POST":

        form = CustomerAddressForm(request.POST)

        if form.is_valid():

            address = form.save(commit=False)
            address.customer = request.user

            if address.is_default:
                CustomerAddress.objects.filter(
                    customer=request.user
                ).update(is_default=False)

            elif not CustomerAddress.objects.filter(
                customer=request.user
            ).exists():
                address.is_default = True

            address.save()

            messages.success(request, "Address added successfully!")

            return redirect("address_list")

    else:
        form = CustomerAddressForm()

    return render(
        request,
        "accounts/address_form.html",
        {"form": form, "title": "Add New Address"}
    )



@role_required("CUSTOMER")
def customer_profile(request):

    if request.method == "POST":
        form = CustomerProfileForm(
            request.POST,
            instance=request.user
        )

        if form.is_valid():
            form.save()
            messages.success(
                request,
                "Profile updated successfully!"
            )
            return redirect("customer_profile")

    else:
        form = CustomerProfileForm(instance=request.user)

    return render(
        request,
        "accounts/profile.html",
        {"form": form}
    )



# Edit address
@role_required("CUSTOMER")
def edit_address(request, address_id):

    address = get_object_or_404(
        CustomerAddress,
        id=address_id,
        customer=request.user
    )

    if request.method == "POST":

        form = CustomerAddressForm(
            request.POST,
            instance=address
        )

        if form.is_valid():

            updated_address = form.save(commit=False)

            if updated_address.is_default:
                CustomerAddress.objects.filter(
                    customer=request.user
                ).exclude(id=address.id).update(is_default=False)
            elif address.is_default:
                updated_address.is_default = False

            updated_address.save()

            if address.is_default and not updated_address.is_default:
                next_address = CustomerAddress.objects.filter(
                    customer=request.user
                ).exclude(id=address.id).order_by("-created_at").first()
                if next_address:
                    next_address.is_default = True
                    next_address.save(update_fields=["is_default"])

            messages.success(request, "Address updated successfully!")

            return redirect("address_list")

    else:
        form = CustomerAddressForm(instance=address)

    return render(
        request,
        "accounts/address_form.html",
        {
            "form": form,
            "title": "Edit Address"
        }
    )


# Delete address
@role_required("CUSTOMER")
@require_POST
def delete_address(request, address_id):

    address = get_object_or_404(
        CustomerAddress,
        id=address_id,
        customer=request.user
    )

    was_default = address.is_default
    address.delete()

    if was_default:
        next_address = CustomerAddress.objects.filter(
            customer=request.user
        ).order_by("-created_at").first()
        if next_address:
            next_address.is_default = True
            next_address.save(update_fields=["is_default"])

    messages.success(request, "Address deleted successfully!")

    return redirect("address_list")