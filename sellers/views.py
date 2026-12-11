from django.shortcuts import render, redirect, get_object_or_404
from django.shortcuts import render, redirect
from django.contrib import messages
from django.views.decorators.http import require_POST

from accounts.decorators import role_required
from .forms import SellerRegistrationForm

from products.forms import ProductForm
from products.models import Product


# View Seller Products
@role_required("SELLER")
def seller_product_list(request):

    products = Product.objects.filter(
        seller=request.user.seller_profile
    ).order_by("-created_at")

    return render(
        request,
        "sellers/product_list.html",
        {
            "products": products
        }
    )


# Seller Dashboard
@role_required("SELLER")
def seller_dashboard(request):

    seller_profile = None
    products = Product.objects.none()

    if hasattr(request.user, "seller_profile"):
        seller_profile = request.user.seller_profile
        products = seller_profile.products.all()

    context = {
        "seller_profile": seller_profile,

        "total_products": products.count(),

        "pending_products": products.filter(
            approval_status=Product.ApprovalStatus.PENDING
        ).count(),

        "approved_products": products.filter(
            approval_status=Product.ApprovalStatus.APPROVED
        ).count(),

        "rejected_products": products.filter(
            approval_status=Product.ApprovalStatus.REJECTED
        ).count(),

        "active_products": products.filter(
            status=Product.Status.ACTIVE
        ).count(),

        "out_of_stock_products": products.filter(
            status=Product.Status.OUT_OF_STOCK
        ).count(),
    }

    return render(
        request,
        "sellers/seller_dashboard.html",
        context
    )


# Seller Registration
def seller_register(request):

    if request.method == "POST":
        form = SellerRegistrationForm(request.POST)

        if form.is_valid():
            form.save()

            messages.success(
                request,
                "Seller registration successful! Your store is awaiting admin verification."
            )

            return redirect("login")

    else:
        form = SellerRegistrationForm()

    return render(
        request,
        "sellers/seller_register.html",
        {"form": form}
    )
# Add Saree Product
@role_required("SELLER")
def seller_add_product(request):

    if request.method == "POST":

        form = ProductForm(
            request.POST,
            request.FILES
        )

        if form.is_valid():

            product = form.save(commit=False)

            product.seller = request.user.seller_profile

            product.approval_status = Product.ApprovalStatus.PENDING

            product.save()

            messages.success(
                request,
                "Saree added successfully!"
            )

            return redirect("seller_dashboard")

    else:
        form = ProductForm()

    return render(
        request,
        "sellers/product_form.html",
        {
            "form": form
        }
    )
# Edit Saree Product
@role_required("SELLER")
def seller_edit_product(request, product_id):

    product = get_object_or_404(
        Product,
        id=product_id,
        seller=request.user.seller_profile
    )

    if request.method == "POST":

        form = ProductForm(
            request.POST,
            request.FILES,
            instance=product
        )

        if form.is_valid():

            form.save()

            messages.success(
                request,
                "Saree updated successfully!"
            )

            return redirect("seller_product_list")

    else:
        form = ProductForm(instance=product)

    return render(
        request,
        "sellers/product_form.html",
        {
            "form": form,
            "edit_mode": True
        }
    )


# Delete Saree Product
@role_required("SELLER")
@require_POST
def seller_delete_product(request, product_id):

    product = get_object_or_404(
        Product,
        id=product_id,
        seller=request.user.seller_profile
    )

    if request.method == "POST":

        # Check whether this product has previous orders
        from orders.models import OrderItem

        has_orders = OrderItem.objects.filter(
            product=product
        ).exists()

        if has_orders:
            messages.error(
                request,
                "This saree cannot be deleted because customers have already ordered it. "
                "Please archive the product instead."
            )
        else:
            product.delete()

            messages.success(
                request,
                "Saree deleted successfully!"
            )

        return redirect("seller_product_list")

    return redirect("seller_product_list")
