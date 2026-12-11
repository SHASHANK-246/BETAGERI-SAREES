from django.urls import path
from . import views

urlpatterns = [
    path(
        "order/<int:order_id>/",
        views.payment_page,
        name="payment_page"
    ),

    path(
        "order/<int:order_id>/process/",
        views.process_mock_payment,
        name="process_mock_payment"
    ),

    path(
        "success/<int:payment_id>/",
        views.payment_success,
        name="payment_success"
    ),

    path(
    "receipt/<int:payment_id>/",
    views.download_payment_receipt,
    name="download_payment_receipt"
),
]