from django.db import models
from django.conf import settings
from products.models import Product
from decimal import Decimal


class Review(models.Model):

    RATING_CHOICES = [
        (Decimal("1.0"), "1 Star"),
        (Decimal("1.5"), "1.5 Stars"),
        (Decimal("2.0"), "2 Stars"),
        (Decimal("2.5"), "2.5 Stars"),
        (Decimal("3.0"), "3 Stars"),
        (Decimal("3.5"), "3.5 Stars"),
        (Decimal("4.0"), "4 Stars"),
        (Decimal("4.5"), "4.5 Stars"),
        (Decimal("5.0"), "5 Stars"),
    ]

    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="reviews"
    )

    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="reviews"
    )

    rating = models.DecimalField(
        max_digits=2,
        decimal_places=1,
        choices=RATING_CHOICES
    )

    comment = models.TextField()

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        unique_together = ("customer", "product")

    def __str__(self):
        return f"{self.customer.username} - {self.product.name}"    

    @property
    def rating_percentage(self):
        return (self.rating / Decimal("5")) * Decimal("100")