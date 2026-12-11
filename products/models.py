
from django.db import models
from django.utils.text import slugify
from sellers.models import SellerProfile


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(unique=True, blank=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Product(models.Model):

    class Fabric(models.TextChoices):
        SILK = "SILK", "Silk"
        COTTON = "COTTON", "Cotton"
        LINEN = "LINEN", "Linen"
        OTHER = "OTHER", "Other"

    class WeaveType(models.TextChoices):
        HANDLOOM = "HANDLOOM", "Handloom"
        POWERLOOM = "POWERLOOM", "Powerloom"
        OTHER = "OTHER", "Other"

    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        ACTIVE = "ACTIVE", "Active"
        OUT_OF_STOCK = "OUT_OF_STOCK", "Out of Stock"
        ARCHIVED = "ARCHIVED", "Archived"

    class ApprovalStatus(models.TextChoices):
        PENDING = "PENDING", "Pending Review"
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"

    seller = models.ForeignKey(
        SellerProfile,
        on_delete=models.PROTECT,
        related_name="products"
    )

    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name="products"
    )

    name = models.CharField(max_length=200)
    slug = models.SlugField(unique=True, blank=True)
    description = models.TextField()

    fabric = models.CharField(max_length=20, choices=Fabric.choices)
    weave_type = models.CharField(max_length=20, choices=WeaveType.choices)
    colour = models.CharField(max_length=50)

    saree_length = models.DecimalField(
        max_digits=4,
        decimal_places=2,
        default=5.50
    )

    blouse_piece = models.BooleanField(default=True)

    price = models.DecimalField(max_digits=10, decimal_places=2)
    stock = models.PositiveIntegerField(default=1)

    cover_image = models.ImageField(
        upload_to="products/covers/",
        blank=True
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        if self.stock <= 0:
            self.status = self.Status.OUT_OF_STOCK

        if not self.slug:
            base_slug = slugify(self.name)
            slug = base_slug
            counter = 1

            while Product.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1

            self.slug = slug

        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

    approval_status = models.CharField(
        max_length=20,
        choices=ApprovalStatus.choices,
        default=ApprovalStatus.PENDING
    )


class ProductImage(models.Model):
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="images"
    )

    image = models.ImageField(upload_to="products/gallery/")
    alt_text = models.CharField(max_length=200, blank=True)

    def __str__(self):
        return f"Image for {self.product.name}"


