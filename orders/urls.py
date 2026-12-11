from django.urls import path
from . import views

urlpatterns = [
    path("checkout/", views.checkout, name="checkout"),

    path(
        "success/<int:order_id>/",
        views.order_success,
        name="order_success"
    ),
    path(
    "history/",
    views.order_history,
    name="order_history"
    ),
    path(
    "detail/<int:order_id>/",
    views.order_detail,
    name="order_detail"
    ),
    path(
    "seller/",
    views.seller_orders,
    name="seller_orders"
    ),
    path(
    "seller/update-status/<int:item_id>/",
    views.seller_update_order_status,
    name="seller_update_order_status"
    ),
    path(
        "cancel/<int:order_id>/",
        views.cancel_order,
        name="cancel_order"
    ),

]