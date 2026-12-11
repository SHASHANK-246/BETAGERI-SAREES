
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.views.decorators.http import require_POST
from products.models import Product


def valid_quantity(value):
    """Return a positive integer or None for invalid values."""

    if isinstance(value, bool):
        return None

    if isinstance(value, int) and value > 0:
        return value

    if isinstance(value, str) and value.isdecimal():
        quantity = int(value)
        return quantity if quantity > 0 else None

    return None


@require_POST
def add_to_cart(request, product_id):

    product = get_object_or_404(
        Product,
        id=product_id,
        status=Product.Status.ACTIVE,
        approval_status=Product.ApprovalStatus.APPROVED,
        seller__is_verified=True,
        stock__gt=0
    )

    cart = request.session.get("cart", {})

    if not isinstance(cart, dict):
        cart = {}

    product_id = str(product.id)
    current_quantity = valid_quantity(cart.get(product_id, 0))

    if current_quantity is None:
        if product_id in cart:
            cart.pop(product_id)
            messages.warning(request, "Invalid cart quantity was removed.")

        current_quantity = 0

    if current_quantity < product.stock:
        cart[product_id] = current_quantity + 1
        request.session["cart"] = cart
        request.session.modified = True

        messages.success(request, "Saree added to your cart!")
    else:
        messages.warning(request, "Maximum available stock reached.")

    return redirect("cart_view")


@require_POST
def update_cart_quantity(request, product_id):

    if request.method == "POST":

        cart = request.session.get("cart", {})

        if not isinstance(cart, dict):
            request.session["cart"] = {}
            request.session.modified = True
            messages.error(request, "Invalid cart. Please add your products again.")
            return redirect("cart_view")

        product_id = str(product_id)
        current_quantity = valid_quantity(cart.get(product_id))
        action = request.POST.get("action")

        if current_quantity is None:
            cart.pop(product_id, None)
            request.session["cart"] = cart
            request.session.modified = True
            messages.error(request, "Invalid quantity. Please add the saree again.")
            return redirect("cart_view")

        product = get_object_or_404(
            Product,
            id=product_id,
            status=Product.Status.ACTIVE,
            approval_status=Product.ApprovalStatus.APPROVED,
            seller__is_verified=True,
            stock__gt=0
        )

        if current_quantity > product.stock:
            current_quantity = product.stock
            cart[product_id] = current_quantity

        if action == "increase":

            if current_quantity < product.stock:
                cart[product_id] = current_quantity + 1
                messages.success(request, "Quantity increased.")
            else:
                messages.warning(request, "Maximum available stock reached.")

        elif action == "decrease":

            if current_quantity > 1:
                cart[product_id] = current_quantity - 1
                messages.success(request, "Quantity decreased.")
            else:
                cart.pop(product_id, None)
                messages.success(request, "Saree removed from cart.")

        else:
            messages.error(request, "Invalid cart action.")

        request.session["cart"] = cart
        request.session.modified = True

    return redirect("cart_view")


@require_POST
def remove_from_cart(request, product_id):

    cart = request.session.get("cart", {})

    if not isinstance(cart, dict):
        cart = {}

    product_id = str(product_id)

    if product_id in cart:
        cart.pop(product_id)
        messages.success(request, "Saree removed from your cart.")

    request.session["cart"] = cart
    request.session.modified = True

    return redirect("cart_view")


def cart_view(request):

    cart = request.session.get("cart", {})

    if not isinstance(cart, dict):
        cart = {}

    cart_items = []
    grand_total = 0
    cart_changed = False

    # Remove malformed cart entries before querying products
    for product_id, quantity in list(cart.items()):

        valid_id = (
            not isinstance(product_id, bool)
            and str(product_id).isdecimal()
            and int(product_id) > 0
        )

        valid_qty = valid_quantity(quantity)

        if not valid_id or valid_qty is None:
            cart.pop(product_id, None)
            cart_changed = True

    products = Product.objects.filter(
        id__in=cart.keys(),
        status=Product.Status.ACTIVE,
        approval_status=Product.ApprovalStatus.APPROVED,
        seller__is_verified=True,
        stock__gt=0
    )

    available_ids = {str(product.id) for product in products}

    # Remove products that are no longer available
    for product_id in list(cart.keys()):

        if product_id not in available_ids:
            cart.pop(product_id, None)
            cart_changed = True
            messages.warning(
                request,
                "An unavailable saree was removed from your cart."
            )

    for product in products:

        quantity = valid_quantity(cart.get(str(product.id)))

        if quantity is None:
            cart.pop(str(product.id), None)
            cart_changed = True
            continue

        if quantity > product.stock:
            quantity = product.stock
            cart[str(product.id)] = quantity
            cart_changed = True

            messages.warning(
                request,
                f"Only {product.stock} pieces of {product.name} are available."
            )

        subtotal = product.price * quantity

        cart_items.append({
            "product": product,
            "quantity": quantity,
            "subtotal": subtotal
        })

        grand_total += subtotal

    if cart_changed:
        request.session["cart"] = cart
        request.session.modified = True

    context = {
        "cart_items": cart_items,
        "grand_total": grand_total,
    }

    return render(request, "cart/cart.html", context)
    