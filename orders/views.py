
import uuid

from accounts.models import CustomerAddress
from accounts.decorators import role_required

from django.views.decorators.http import require_POST
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.core.mail import send_mail

from payments.models import Payment
from products.models import Product
from .models import Order, OrderItem
from .forms import CheckoutForm


def get_valid_cart(cart):
    """Validate cart product IDs and quantities."""

    if not isinstance(cart, dict):
        return None

    clean_cart = {}

    for product_id, quantity in cart.items():

        if isinstance(product_id, bool) or not str(product_id).isdecimal():
            return None

        if isinstance(quantity, bool):
            return None

        if not (
            isinstance(quantity, int)
            or (
                isinstance(quantity, str)
                and quantity.isdecimal()
            )
        ):
            return None

        product_id = int(product_id)
        quantity = int(quantity)

        if product_id <= 0 or quantity <= 0:
            return None

        clean_cart[str(product_id)] = quantity

    return clean_cart

@login_required
def checkout(request):

    if request.user.role != "CUSTOMER":
        messages.error(request, "Only customers can place orders.")
        return redirect("home")

    cart = get_valid_cart(request.session.get("cart", {}))

    if cart is None:
        messages.error(
            request,
            "Your cart contains invalid quantities. Please update your cart."
        )
        request.session["cart"] = {}
        request.session.modified = True
        return redirect("cart_view")

    if not cart:
        messages.warning(request, "Your cart is empty.")
        return redirect("cart_view")

    # Get saved addresses belonging to this customer
    addresses = CustomerAddress.objects.filter(
        customer=request.user
    ).order_by("-is_default", "-created_at")

    if request.method == "POST":

        form = CheckoutForm(request.POST)

        if form.is_valid():

            delivery_data = form.cleaned_data.copy()

            saved_address_id = request.POST.get("saved_address_id")

            if saved_address_id:
                try:
                    saved_address = CustomerAddress.objects.get(
                        id=saved_address_id,
                        customer=request.user
                    )

                except CustomerAddress.DoesNotExist:
                    messages.error(
                        request,
                        "Invalid saved delivery address."
                    )
                    return redirect("checkout")

                delivery_data.update({
                    "full_name": saved_address.full_name,
                    "phone_number": saved_address.phone_number,
                    "address_line_1": saved_address.address_line,
                    "address_line_2": saved_address.landmark,
                    "city": saved_address.city,
                    "state": saved_address.state,
                    "pincode": saved_address.pincode,
                })

            with transaction.atomic():

                # Get and lock available products
                products = list(
                    Product.objects.select_for_update().filter(
                        id__in=cart.keys(),
                        status=Product.Status.ACTIVE,
                        approval_status=Product.ApprovalStatus.APPROVED,
                        seller__is_verified=True,
                        stock__gt=0
                    )
                )
                # Check whether all cart products are available
                if len(products) != len(cart):
                    messages.error(
                        request,
                        "Some products are no longer available."
                    )
                    return redirect("cart_view")

                grand_total = 0
                order_items = []

                # Step 1: Calculate total and collect products
                for product in products:

                    quantity = int(
                        cart.get(str(product.id), 0)
                    )

                    if quantity <= 0 or quantity > product.stock:
                        messages.error(
                            request,
                            f"Insufficient stock for {product.name}."
                        )
                        return redirect("cart_view")

                    subtotal = product.price * quantity
                    grand_total += subtotal

                    order_items.append((product, quantity))

                # Step 2: Create ONE order for the entire cart
                order = Order.objects.create(
                    customer=request.user,
                    full_name=delivery_data["full_name"],
                    phone_number=delivery_data["phone_number"],
                    email=delivery_data["email"],
                    address_line_1=delivery_data["address_line_1"],
                    address_line_2=delivery_data["address_line_2"],
                    city=delivery_data["city"],
                    state=delivery_data["state"],
                    pincode=delivery_data["pincode"],
                    total_amount=grand_total,
                )

                # Step 3: Create all order items under the same order
                for product, quantity in order_items:

                    OrderItem.objects.create(
                        order=order,
                        product=product,
                        quantity=quantity,
                        unit_price=product.price
                    )

                    # Reduce product stock
                    product.stock -= quantity

                    if product.stock == 0:
                        product.status = Product.Status.OUT_OF_STOCK

                    product.save(
                        update_fields=["stock", "status", "updated_at"]
                    )

            # Send order confirmation email
            try:
                send_mail(
                    subject="Betageri - Your Order Has Been Placed!",
                    message=f"""
Hello {order.full_name},

Thank you for shopping with Betageri!

Your order has been placed successfully.

Order Number: #{order.id}
Order Amount: Rs. {order.total_amount}
Order Status: {order.get_status_display()}

We will notify you when your order is confirmed and shipped.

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
                    "Your order was placed, but the confirmation email could not be sent."
                )

            # Clear cart after successful order placement
            request.session["cart"] = {}
            request.session.modified = True

            messages.success(
                request,
                "Your order has been placed successfully!"
            )

            return redirect("payment_page", order_id=order.id)

    else:
        form = CheckoutForm()

    return render(
        request,
        "orders/checkout.html",
        {
            "form": form,
            "cart": cart,
            "addresses": addresses
        }
    )


@login_required
def order_success(request, order_id):

    order = get_object_or_404(
        Order,
        id=order_id,
        customer=request.user
    )

    return render(
        request,
        "orders/order_success.html",
        {"order": order}
    )


@login_required
def order_history(request):

    if request.user.role != "CUSTOMER":
        messages.error(
            request,
            "Only customers can view their orders."
        )
        return redirect("home")

    orders = Order.objects.filter(
        customer=request.user
    ).order_by("-created_at")

    return render(
        request,
        "orders/order_history.html",
        {"orders": orders}
    )


@login_required
def order_detail(request, order_id):

    if request.user.role != "CUSTOMER":
        messages.error(
            request,
            "Only customers can view order details."
        )
        return redirect("home")

    order = get_object_or_404(
        Order,
        id=order_id,
        customer=request.user
    )

    payment = order.payments.filter(
        status__in=["SUCCESS", "REFUNDED"]
    ).first()

    return render(
        request,
        "orders/order_detail.html",
        {
            "order": order,
            "payment": payment
        }
    )


@login_required
def seller_orders(request):

    if request.user.role != "SELLER":
        messages.error(
            request,
            "Only sellers can view their orders."
        )
        return redirect("home")

    orders = (
        Order.objects.filter(
            items__product__seller__user=request.user
        )
        .prefetch_related(
            "items__product",
            "items__product__images"
        )
        .distinct()
        .order_by("-created_at")
    )

    return render(
        request,
        "orders/seller_orders.html",
        {
            "orders": orders,
            "fulfillment_choices": OrderItem.FulfillmentStatus.choices
        }
    )


# Seller Update Individual Order Item Status
@role_required("SELLER")
@require_POST
def seller_update_order_status(request, item_id):

    item = get_object_or_404(
        OrderItem,
        id=item_id,
        product__seller__user=request.user
    )

    # Prevent sellers from updating cancelled orders
    if item.order.status == Order.Status.CANCELLED:
        messages.error(
            request,
            "This order has been cancelled. Status cannot be updated."
        )
        return redirect("seller_orders")

    new_status = request.POST.get("fulfillment_status")

    # Validate seller status selection
    if (
        new_status not in OrderItem.FulfillmentStatus.values
        or new_status == OrderItem.FulfillmentStatus.CANCELLED
    ):
        messages.error(request, "Invalid order status.")
        return redirect("seller_orders")

    # Store previous status
    old_status = item.fulfillment_status

    # Update individual saree status
    item.fulfillment_status = new_status
    item.save(update_fields=["fulfillment_status"])

    # Get the parent order
    order = item.order

    # Get all saree fulfillment statuses
    statuses = list(
        order.items.values_list(
            "fulfillment_status",
            flat=True
        )
    )

    # Calculate overall order status
    if all(status == "DELIVERED" for status in statuses):
        order.status = Order.Status.DELIVERED

    elif all(status in ["SHIPPED", "DELIVERED"] for status in statuses):
        order.status = Order.Status.SHIPPED

    elif all(status in ["PACKED", "SHIPPED", "DELIVERED"] for status in statuses):
        order.status = Order.Status.CONFIRMED

    else:
        order.status = Order.Status.PENDING

    # Save overall order status
    order.save(update_fields=["status", "updated_at"])

    # Send email notification when status changes
    if old_status != new_status:
        try:
            send_mail(
                subject="Betageri - Your Saree Order Status Updated",
                message=f"""
Hello {order.full_name},

Your saree order status has been updated!

Order Number: #{order.id}
Saree Name: {item.product.name}
New Item Status: {item.get_fulfillment_status_display()}
Overall Order Status: {order.get_status_display()}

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
                "Status updated, but the email notification could not be sent."
            )

    messages.success(
        request,
        f"Status updated for {item.product.name}."
    )

    return redirect("seller_orders")


# Customer Cancel Order
@login_required
@require_POST
def cancel_order(request, order_id):

    # Only customers can cancel orders
    if request.user.role != "CUSTOMER":
        messages.error(
            request,
            "Only customers can cancel orders."
        )
        return redirect("home")

    with transaction.atomic():

        # Get only the logged-in customer's order
        order = get_object_or_404(
            Order.objects.select_for_update(),
            id=order_id,
            customer=request.user
        )

        # Check whether the order can be cancelled
        if order.status not in [
            Order.Status.PENDING,
            Order.Status.CONFIRMED
        ]:
            messages.error(
                request,
                "This order cannot be cancelled."
            )
            return redirect("order_detail", order_id=order.id)

        # Get and lock all order items
        items = list(
            order.items.select_for_update().select_related("product")
        )

        # Do not allow cancellation if any item is shipped or delivered
        if any(
            item.fulfillment_status in ["SHIPPED", "DELIVERED"]
            for item in items
        ):
            messages.error(
                request,
                "This order cannot be cancelled because a saree has already been shipped or delivered."
            )
            return redirect("order_detail", order_id=order.id)

        # Restore stock for every saree
        for item in items:

            product = Product.objects.select_for_update().get(
                id=item.product_id
            )

            product.stock += item.quantity

            # Reactivate only eligible products
            if (
                product.status == Product.Status.OUT_OF_STOCK
                and product.approval_status == Product.ApprovalStatus.APPROVED
                and product.seller.is_verified
            ):
                product.status = Product.Status.ACTIVE

            product.save(
                update_fields=["stock", "status", "updated_at"]
            )

        # Cancel all saree items
        order.items.update(
            fulfillment_status=OrderItem.FulfillmentStatus.CANCELLED
        )

        # Cancel the overall order
        order.status = Order.Status.CANCELLED
        order.save(update_fields=["status", "updated_at"])

        # Process mock refund for successful payment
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

        # Send order cancellation email
        try:
            send_mail(
                subject="Betageri - Your Order Has Been Cancelled",
                message=f"""
Hello {order.full_name},

Your order has been cancelled successfully.

Order Number: #{order.id}
Order Amount: Rs. {order.total_amount}
Order Status: Cancelled

The stock has been restored.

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
                "Your order was cancelled, but we could not send the email notification."
            )

        # Send mock refund confirmation email
        if payment:

            try:
                send_mail(
                    subject="Betageri - Your Refund Has Been Processed",
                    message=f"""
Hello {order.full_name},

Your refund has been processed successfully.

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
                    "Your refund was processed, but we could not send the refund email."
                )

    messages.success(
        request,
        f"Order #{order.id} has been cancelled successfully."
    )

    return redirect("order_detail", order_id=order.id)
