
from django.urls import path
from django.contrib.auth import views as auth_views

from .views import (
    RoleBasedLoginView,
    customer_register,
    address_list,
    add_address,
    edit_address,
    delete_address,
    customer_profile,
)

urlpatterns = [
    # Login and Logout
    path("login/", RoleBasedLoginView.as_view(), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),

    # Customer Registration
    path("register/", customer_register, name="customer_register"),

    # Customer Addresses
    path("addresses/", address_list, name="address_list"),
    path("addresses/add/", add_address, name="add_address"),
    path("addresses/edit/<int:address_id>/", edit_address, name="edit_address"),
    path("addresses/delete/<int:address_id>/", delete_address, name="delete_address"),
    path("profile/", customer_profile, name="customer_profile"),
    # Password Reset
path(
    "password-reset/",
    auth_views.PasswordResetView.as_view(
        template_name="accounts/password_reset.html"
    ),
    name="password_reset"
),

path(
    "password-reset/done/",
    auth_views.PasswordResetDoneView.as_view(
        template_name="accounts/password_reset_done.html"
    ),
    name="password_reset_done"
),

path(
    "reset/<uidb64>/<token>/",
    auth_views.PasswordResetConfirmView.as_view(
        template_name="accounts/password_reset_confirm.html"
    ),
    name="password_reset_confirm"
),

path(
    "reset/done/",
    auth_views.PasswordResetCompleteView.as_view(
        template_name="accounts/password_reset_complete.html"
    ),
    name="password_reset_complete"
),
]
