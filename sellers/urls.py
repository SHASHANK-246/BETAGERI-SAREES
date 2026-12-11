from django.urls import path
from . import views

urlpatterns = [
    path(
        "register/",
        views.seller_register,
        name="seller_register"
    ),

    path(
        "add-product/",
        views.seller_add_product,
        name="seller_add_product"
    ),
    path(
    "my-products/",
    views.seller_product_list,
    name="seller_product_list"
    ),
    path(
    "edit-product/<int:product_id>/",
    views.seller_edit_product,
    name="seller_edit_product"
),

    path(
    "delete-product/<int:product_id>/",
    views.seller_delete_product,
    name="seller_delete_product"
),
]