from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.decorators.http import require_POST

from .models import Wishlist
from products.models import Product


@login_required
@require_POST
def add_to_wishlist(request, product_id):

    if request.user.role != "CUSTOMER":
        messages.error(request, "Only customers can use the wishlist.")
        return redirect("home")

    product = get_object_or_404(
        Product,
        id=product_id,
        status=Product.Status.ACTIVE,
        approval_status=Product.ApprovalStatus.APPROVED,
        seller__is_verified=True,
        stock__gt=0,
    )

    wishlist_item, created = Wishlist.objects.get_or_create(
        customer=request.user,
        product=product
    )

    if created:
        messages.success(request, "Product added to your wishlist.")
    else:
        messages.info(request, "Product is already in your wishlist.")

    return redirect("product_detail", product_id=product.id)


@login_required
def wishlist_view(request):

    if request.user.role != "CUSTOMER":
        messages.error(request, "Only customers can view the wishlist.")
        return redirect("home")

    wishlist_items = Wishlist.objects.filter(
        customer=request.user
    ).select_related("product")

    return render(
        request,
        "wishlist/wishlist.html",
        {"wishlist_items": wishlist_items}
    )


@login_required
@require_POST
def remove_from_wishlist(request, wishlist_id):

    if request.user.role != "CUSTOMER":
        messages.error(request, "Only customers can use the wishlist.")
        return redirect("home")

    item = get_object_or_404(
        Wishlist,
        id=wishlist_id,
        customer=request.user
    )

    item.delete()

    messages.success(request, "Product removed from your wishlist.")

    return redirect("wishlist")