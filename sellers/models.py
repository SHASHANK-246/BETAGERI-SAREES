
from django.conf import settings
from django.db import models


class SellerProfile(models.Model):

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="seller_profile"
    )

    store_name = models.CharField(max_length=150)

    description = models.TextField(blank=True)

    phone_number = models.CharField(max_length=15, blank=True)

    city = models.CharField(max_length=100)

    state = models.CharField(
        max_length=100,
        default="Karnataka"
    )

    pincode = models.CharField(max_length=10, blank=True)

    is_verified = models.BooleanField(default=False)
    is_rejected = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.store_name
    