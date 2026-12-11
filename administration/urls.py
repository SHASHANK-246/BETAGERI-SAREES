from django.urls import path
from . import views

urlpatterns = [
    path(
        "sellers/",
        views.seller_verification_list,
        name="seller_verification_list"
    ),

    path(
        "sellers/<int:seller_id>/approve/",
        views.approve_seller,
        name="approve_seller"
    ),

    path(
        "sellers/<int:seller_id>/reject/",
        views.reject_seller,
        name="reject_seller"
    ),

    path(
    "customers/",
    views.customer_list,
    name="customer_list"
    ),

    path(
    "orders/",
    views.order_list,
    name="admin_order_list"
    ),


    path(
    "orders/<int:order_id>/",
    views.order_detail,
    name="admin_order_detail"
    ),

    path(
    "orders/<int:order_id>/update-status/",
    views.admin_update_order_status,
    name="admin_update_order_status"
    ),

    path(
    "orders/<int:order_id>/cancel/",
    views.admin_cancel_order,
    name="admin_cancel_order"
    ),

    path(
    "products/",
    views.admin_product_list,
    name="admin_product_list"
    ),

    path(
    "products/<int:product_id>/update-status/",
    views.admin_update_product_status,
    name="admin_update_product_status"
    ),

    path(
    "products/<int:product_id>/update-approval/",
    views.admin_update_product_approval,
    name="admin_update_product_approval"
    ),
]