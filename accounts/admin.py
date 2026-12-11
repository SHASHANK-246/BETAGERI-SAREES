
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        ("Betageri Information", {
            "fields": ("role", "phone_number")
        }),
    )

    add_fieldsets = UserAdmin.add_fieldsets + (
        ("Betageri Information", {
            "fields": ("role", "phone_number")
        }),
    )

    list_display = (
        "username",
        "email",
        "role",
        "is_staff",
        "is_active",
    )






