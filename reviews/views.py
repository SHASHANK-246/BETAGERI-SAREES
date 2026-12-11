
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required

from products.models import Product
from orders.models import OrderItem
from .models import Review
from .forms import ReviewForm


@login_required
def add_review(request, product_id):

    if request.user.role != "CUSTOMER":
        messages.error(request, "Only customers can write reviews.")
        return redirect("home")

    product = get_object_or_404(
        Product,
        id=product_id,
        status=Product.Status.ACTIVE,
        approval_status=Product.ApprovalStatus.APPROVED,
        seller__is_verified=True,
    )

    # Check whether this product was delivered to the customer
    purchased = OrderItem.objects.filter(
        order__customer=request.user,
        product=product,
        fulfillment_status=OrderItem.FulfillmentStatus.DELIVERED
    ).exists()

    if not purchased:
        messages.error(
            request,
            "You can review this saree only after it is delivered."
        )
        return redirect("product_detail", product_id=product.id)

    existing_review = Review.objects.filter(
        customer=request.user,
        product=product
    ).first()

    if existing_review:
        messages.info(request, "You have already reviewed this saree.")
        return redirect("product_detail", product_id=product.id)

    if request.method == "POST":
        form = ReviewForm(request.POST)

        if form.is_valid():
            review = form.save(commit=False)
            review.customer = request.user
            review.product = product
            review.save()

            messages.success(
                request,
                "Your review has been submitted successfully."
            )

            return redirect("product_detail", product_id=product.id)

    else:
        form = ReviewForm()

    return render(
        request,
        "reviews/add_review.html",
        {"form": form, "product": product}
    )


@login_required
def edit_review(request, review_id):

    review = get_object_or_404(
        Review,
        id=review_id,
        customer=request.user
    )

    if request.user.role != "CUSTOMER":
        messages.error(request, "Only customers can edit reviews.")
        return redirect("home")

    if request.method == "POST":
        form = ReviewForm(request.POST, instance=review)

        if form.is_valid():
            form.save()

            messages.success(
                request,
                "Your review has been updated successfully."
            )

            return redirect(
                "product_detail",
                product_id=review.product.id
            )

    else:
        form = ReviewForm(instance=review)

    return render(
        request,
        "reviews/edit_review.html",
        {
            "form": form,
            "review": review,
            "product": review.product
        }
    )