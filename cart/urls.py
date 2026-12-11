from django.urls import path
from . import views

urlpatterns = [
    path("add/<int:product_id>/", views.add_to_cart, name="add_to_cart"),

    path("update/<int:product_id>/", views.update_cart_quantity, name="update_cart_quantity"),

    path("remove/<int:product_id>/", views.remove_from_cart, name="remove_from_cart"),

    path("", views.cart_view, name="cart_view"),
]