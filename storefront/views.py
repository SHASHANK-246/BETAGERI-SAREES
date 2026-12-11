from orders.models import OrderItem
from django.shortcuts import render, get_object_or_404
from django.db.models import Q, Avg, Count

from reviews.models import Review
from products.models import Product, Category


def home(request):
    return render(request, "storefront/home.html")

def product_list(request):
    search_query = request.GET.get("q", "")
    category_slug = request.GET.get("category", "")
    fabric = request.GET.get("fabric", "")
    weave_type = request.GET.get("weave", "")

    products = Product.objects.filter(
        status=Product.Status.ACTIVE,
        approval_status=Product.ApprovalStatus.APPROVED,
        seller__is_verified=True,
        stock__gt=0
    ).select_related("seller", "category").annotate(
        average_rating=Avg("reviews__rating"),
        review_count=Count("reviews")
    )

    if search_query:
        products = products.filter(
            Q(name__icontains=search_query) |
            Q(description__icontains=search_query) |
            Q(colour__icontains=search_query)
        )

    if category_slug:
        products = products.filter(category__slug=category_slug)

    if fabric:
        products = products.filter(fabric=fabric)

    if weave_type:
        products = products.filter(weave_type=weave_type)

    categories = Category.objects.filter(is_active=True)

    context = {
        "products": products,
        "categories": categories,
        "search_query": search_query,
        "selected_category": category_slug,
    }

    return render(request, "storefront/product_list.html", context)


def product_detail(request, product_id):
    product = get_object_or_404(
        Product,
        id=product_id,
        status=Product.Status.ACTIVE,
        approval_status=Product.ApprovalStatus.APPROVED,
        seller__is_verified=True,
        stock__gt=0
    )

    reviews = Review.objects.filter(
        product=product
    ).select_related("customer")

    for review in reviews:
        review.is_verified_purchase = OrderItem.objects.filter(
            order__customer=review.customer,
            product=product,
            fulfillment_status=OrderItem.FulfillmentStatus.DELIVERED
        ).exists()

    rating_data = reviews.aggregate(
        average=Avg("rating"),
        total=Count("id")
    )

    average_rating = rating_data["average"]

    if average_rating is not None:
        average_rating_percentage = (average_rating / 5) * 100
    else:
        average_rating_percentage = 0

    return render(
        request,
        "storefront/product_detail.html",
        {
            "product": product,
            "reviews": reviews,
            "average_rating": average_rating,
            "average_rating_percentage": average_rating_percentage,
            "review_count": rating_data["total"]
        }
    )