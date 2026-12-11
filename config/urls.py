from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

from accounts.views import customer_dashboard
from sellers.views import seller_dashboard
from administration.views import admin_dashboard

urlpatterns = [
    # Role-based dashboards
    path(
        "customer/dashboard/",
        customer_dashboard,
        name="customer_dashboard"
    ),

    path(
        "seller/dashboard/",
        seller_dashboard,
        name="seller_dashboard"
    ),

    path(
        "admin/dashboard/",
        admin_dashboard,
        name="admin_dashboard"
    ),

    # Django admin panel
    path("admin/", admin.site.urls),

    # Accounts and storefront
    path("accounts/", include("accounts.urls")),
    path("", include("storefront.urls")),

    path("seller/", include("sellers.urls")),
    path("administration/", include("administration.urls")),

    path("cart/", include("cart.urls")),

    path("orders/", include("orders.urls")),

    path("payments/", include("payments.urls")),

    path("reviews/", include("reviews.urls")),

    path("wishlist/", include("wishlist.urls")),
]

if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT
    )