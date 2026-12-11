from django.contrib import admin
from .models import Category, Product, ProductImage


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 2


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "seller",
        "category",
        "price",
        "stock",
        "status",
        "approval_status",
    )

    list_filter = ("category", "fabric", "weave_type", "status","approval_status")
    search_fields = ("name", "description", "colour")
    prepopulated_fields = {"slug": ("name",)}
    inlines = [ProductImageInline]


admin.site.register(Category)