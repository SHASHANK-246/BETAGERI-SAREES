from django.contrib import admin
from django.core.mail import send_mail
from .models import Order, OrderItem


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = (
        "product",
        "quantity",
        "unit_price",
    )


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "full_name",
        "customer",
        "total_amount",
        "status",
        "created_at",
    )

    list_filter = (
        "status",
        "created_at",
    )

    search_fields = (
        "full_name",
        "phone_number",
        "email",
    )

    readonly_fields = (
        "customer",
        "total_amount",
        "created_at",
        "updated_at",
    )

    inlines = [OrderItemInline]

    def save_model(self, request, obj, form, change):

        old_status = None

        if change:
            old_order = Order.objects.get(pk=obj.pk)
            old_status = old_order.status

        super().save_model(request, obj, form, change)

        if change and old_status != obj.status:

            status_messages = {
                "CONFIRMED": "Your order has been confirmed!",
                "SHIPPED": "Your saree has been shipped!",
                "DELIVERED": "Your order has been delivered!",
                "CANCELLED": "Your order has been cancelled!"
            }

            email_message = status_messages.get(obj.status)

            if email_message:
                send_mail(
                    subject=f"Betageri - Order #{obj.id} Update",
                    message=f"""
Hello {obj.full_name},

{email_message}

Order Number: #{obj.id}
Current Status: {obj.get_status_display()}

Thank you,
Team Betageri
""",
                    from_email=None,
                    recipient_list=[obj.email],
                    fail_silently=False,
                )