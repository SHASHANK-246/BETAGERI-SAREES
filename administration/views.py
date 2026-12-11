from orders.models import Order
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST
from django.db.models import Sum

from accounts.decorators import role_required
from accounts.models import User
from sellers.models import SellerProfile
from products.models import Product
from orders.models import Order


from django.contrib import messages
from django.db import transaction
from django.core.mail import send_mail

from orders.models import Order, OrderItem
from payments.models import Payment
from products.models import Product
import uuid



@role_required("ADMIN")
@require_POST
def admin_update_order_status(request, order_id):

    order = get_object_or_404(
        Order.objects.prefetch_related("items"),
        id=order_id
    )

    new_status = request.POST.get("status")

    allowed_statuses = [
        Order.Status.PENDING,
        Order.Status.CONFIRMED,
        Order.Status.SHIPPED,
        Order.Status.DELIVERED,
    ]

    if new_status not in allowed_statuses:
        messages.error(request, "Invalid order status.")
        return redirect("admin_order_detail", order_id=order.id)

    if order.status == Order.Status.CANCELLED:
        messages.error(request, "Cancelled orders cannot be updated.")
        return redirect("admin_order_detail", order_id=order.id)

    if new_status == Order.Status.PENDING:
        messages.error(request, "An order cannot be moved back to Pending.")
        return redirect("admin_order_detail", order_id=order.id)

    if new_status == Order.Status.CONFIRMED:
        item_status = OrderItem.FulfillmentStatus.PACKED

    elif new_status == Order.Status.SHIPPED:
        item_status = OrderItem.FulfillmentStatus.SHIPPED

    else:
        item_status = OrderItem.FulfillmentStatus.DELIVERED

    old_status = order.status

    with transaction.atomic():

        order.items.exclude(
            fulfillment_status=OrderItem.FulfillmentStatus.CANCELLED
        ).update(fulfillment_status=item_status)

        order.status = new_status
        order.save(update_fields=["status", "updated_at"])

    if old_status != new_status:
        try:
            send_mail(
                subject="Betageri - Your Order Status Updated",
                message=f"""
Hello {order.full_name},

Your order status has been updated by Betageri.

Order Number: #{order.id}
New Order Status: {order.get_status_display()}

Thank you for shopping with Betageri!

Team Betageri
""",
                from_email=None,
                recipient_list=[order.email],
                fail_silently=False,
            )
        except Exception:
            messages.warning(
                request,
                "Status updated, but the email could not be sent."
            )

    messages.success(
        request,
        f"Order #{order.id} status updated successfully."
    )

    return redirect("admin_order_detail", order_id=order.id)



@role_required("ADMIN")
def admin_dashboard(request):

    context = {
        # Customer statistics
        "total_customers": User.objects.filter(role="CUSTOMER").count(),

        # Seller statistics
        "total_sellers": SellerProfile.objects.count(),
        "verified_sellers": SellerProfile.objects.filter(
            is_verified=True,
            is_rejected=False
        ).count(),
        "rejected_sellers": SellerProfile.objects.filter(
            is_rejected=True
        ).count(),

        # Product statistics
        "total_products": Product.objects.count(),
        "active_products": Product.objects.filter(status="ACTIVE").count(),
        "draft_products": Product.objects.filter(status="DRAFT").count(),
        "out_of_stock_products": Product.objects.filter(
            status="OUT_OF_STOCK"
        ).count(),
        "archived_products": Product.objects.filter(
            status="ARCHIVED"
        ).count(),

        # Order statistics
        "total_orders": Order.objects.count(),

        # Revenue excludes cancelled orders
        "total_revenue": Order.objects.exclude(
            status=Order.Status.CANCELLED
        ).aggregate(
            total=Sum("total_amount")
        )["total"] or 0,
    }

    return render(
        request,
        "administration/admin_dashboard.html",
        context
    )


@role_required("ADMIN")
def seller_verification_list(request):
    sellers = SellerProfile.objects.select_related(
        "user"
    ).all().order_by("-created_at")

    return render(
        request,
        "administration/seller_verification_list.html",
        {
            "sellers": sellers
        }
    )


@role_required("ADMIN")
def customer_list(request):

    customers = User.objects.filter(
        role="CUSTOMER"
    ).order_by("-date_joined")

    return render(
        request,
        "administration/customer_list.html",
        {
            "customers": customers
        }
    )



@role_required("ADMIN")
@require_POST
def approve_seller(request, seller_id):
    seller = get_object_or_404(SellerProfile, id=seller_id)

    seller.is_verified = True
    seller.is_rejected = False
    seller.save()

    return redirect("seller_verification_list")


@role_required("ADMIN")
@require_POST
def reject_seller(request, seller_id):
    seller = get_object_or_404(SellerProfile, id=seller_id)

    seller.is_verified = False
    seller.is_rejected = True
    seller.save()

    return redirect("seller_verification_list")



@role_required("ADMIN")
def order_list(request):

    orders = Order.objects.select_related(
        "customer"
    ).all().order_by("-created_at")

    return render(
        request,
        "administration/order_list.html",
        {
            "orders": orders
        }
    )


@role_required("ADMIN")
def order_detail(request, order_id):

    order = get_object_or_404(
        Order.objects.prefetch_related(
            "items__product",
            "payments"
        ).select_related("customer"),
        id=order_id
    )

    return render(
        request,
        "administration/order_detail.html",
        {
            "order": order
        }
    )





@role_required("ADMIN")
@require_POST
def admin_cancel_order(request, order_id):

    with transaction.atomic():

        order = get_object_or_404(
            Order.objects.select_for_update(),
            id=order_id
        )

        if order.status == Order.Status.CANCELLED:
            messages.error(request, "This order is already cancelled.")
            return redirect("admin_order_detail", order_id=order.id)

        items = list(
            order.items.select_for_update().select_related("product")
        )

        if any(
            item.fulfillment_status in [
                OrderItem.FulfillmentStatus.SHIPPED,
                OrderItem.FulfillmentStatus.DELIVERED
            ]
            for item in items
        ):
            messages.error(
                request,
                "Cannot cancel an order containing shipped or delivered items."
            )
            return redirect("admin_order_detail", order_id=order.id)

        # Restore product stock
        for item in items:
            product = Product.objects.select_for_update().get(
                id=item.product_id
            )

            product.stock += item.quantity

            if (
                product.status == Product.Status.OUT_OF_STOCK
                and product.approval_status == Product.ApprovalStatus.APPROVED
                and product.seller.is_verified
            ):
                product.status = Product.Status.ACTIVE

            product.save(update_fields=["stock", "status", "updated_at"])

        # Cancel all order items
        order.items.update(
            fulfillment_status=OrderItem.FulfillmentStatus.CANCELLED
        )

        # Cancel the order
        order.status = Order.Status.CANCELLED
        order.save(update_fields=["status", "updated_at"])

        # Process mock refund if payment was successful
        payment = Payment.objects.select_for_update().filter(
            order=order,
            status=Payment.Status.SUCCESS
        ).first()

        if payment:
            payment.status = Payment.Status.REFUNDED

            payment.refund_reference = (
                f"BETAGERI-MOCK-REFUND-{uuid.uuid4().hex[:12].upper()}"
            )

            payment.save(
                update_fields=[
                    "status",
                    "refund_reference",
                    "updated_at"
                ]
            )

    # Send cancellation email
    try:
        send_mail(
            subject="Betageri - Your Order Has Been Cancelled",
            message=f"""
Hello {order.full_name},

Your order has been cancelled by Betageri administration.

Order Number: #{order.id}
Order Amount: Rs. {order.total_amount}
Order Status: Cancelled

The product stock has been restored.

Thank you,
Team Betageri
""",
            from_email=None,
            recipient_list=[order.email],
            fail_silently=False,
        )
    except Exception:
        messages.warning(
            request,
            "Order cancelled, but cancellation email could not be sent."
        )

    # Send mock refund email
    if payment:
        try:
            send_mail(
                subject="Betageri - Your Refund Has Been Processed",
                message=f"""
Hello {order.full_name},

Your refund has been processed.

Order Number: #{order.id}
Refund Amount: Rs. {payment.amount}
Refund Reference: {payment.refund_reference}
Refund Status: Refunded

Note: This is a simulated refund.
No real money has been transferred.

Thank you,
Team Betageri
""",
                from_email=None,
                recipient_list=[order.email],
                fail_silently=False,
            )
        except Exception:
            messages.warning(
                request,
                "Mock refund processed, but refund email could not be sent."
            )

    messages.success(
        request,
        f"Order #{order.id} cancelled successfully."
    )

    return redirect("admin_order_detail", order_id=order.id)


@role_required("ADMIN")
def admin_product_list(request):

    products = Product.objects.select_related(
        "seller",
        "seller__user",
        "category"
    ).all().order_by("-created_at")

    context = {
        "products": products,
        "total_products": products.count(),
        "draft_products": products.filter(
            status=Product.Status.DRAFT
        ).count(),
        "active_products": products.filter(
            status=Product.Status.ACTIVE
        ).count(),
        "out_of_stock_products": products.filter(
            status=Product.Status.OUT_OF_STOCK
        ).count(),
        "archived_products": products.filter(
            status=Product.Status.ARCHIVED
        ).count(),
        "pending_products": products.filter(
            approval_status=Product.ApprovalStatus.PENDING
        ).count(),

        "rejected_products": products.filter(
            approval_status=Product.ApprovalStatus.REJECTED
        ).count(),
    }

    return render(
        request,
        "administration/admin_product_list.html",
        context
    )



@role_required("ADMIN")
@require_POST
def admin_update_product_status(request, product_id):

    product = get_object_or_404(Product, id=product_id)

    new_status = request.POST.get("status")

    if new_status not in Product.Status.values:
        messages.error(request, "Invalid product status.")
        return redirect("admin_product_list")

    # Do not activate a product with zero stock
    if new_status == Product.Status.ACTIVE and product.stock <= 0:
        messages.error(
            request,
            "Cannot activate a product with zero stock."
        )
        return redirect("admin_product_list")

    product.status = new_status
    product.save(update_fields=["status", "updated_at"])

    messages.success(
        request,
        f"{product.name} status updated successfully."
    )

    return redirect("admin_product_list")   


@role_required("ADMIN")
@require_POST
def admin_update_product_approval(request, product_id):

    product = get_object_or_404(
        Product.objects.select_related("seller__user"),
        id=product_id
    )

    new_status = request.POST.get("approval_status")

    if new_status not in Product.ApprovalStatus.values:
        messages.error(request, "Invalid approval status.")
        return redirect("admin_product_list")

    old_status = product.approval_status

    product.approval_status = new_status
    product.save(update_fields=["approval_status", "updated_at"])

    # Send email only when approval status changes
    if old_status != new_status:

        seller_email = product.seller.user.email

        if seller_email:
            if new_status == Product.ApprovalStatus.APPROVED:

                subject = "Betageri - Your Saree Has Been Approved"

                message = f"""
Hello {product.seller.user.username},

Good news!

Your product "{product.name}" has been approved by Betageri admin.

Your saree is now eligible to appear in our customer shop,
provided it is active, in stock, and your seller account is verified.

Thank you for selling with Betageri.
"""

            elif new_status == Product.ApprovalStatus.REJECTED:

                subject = "Betageri - Product Approval Update"

                message = f"""
Hello {product.seller.user.username},

Your product "{product.name}" has been rejected by Betageri admin.

Please contact Betageri support for more information.

Thank you.
"""

            else:
                subject = None
                message = None

            if subject:
                try:
                    send_mail(
                        subject,
                        message,
                        None,
                        [seller_email],
                        fail_silently=False,
                    )
                except Exception:
                    messages.warning(
                        request,
                        "Approval updated, but seller email could not be sent."
                    )

    messages.success(
        request,
        f"{product.name} approval status updated successfully."
    )

    return redirect("admin_product_list")   