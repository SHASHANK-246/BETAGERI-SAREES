from io import BytesIO
from django.http import HttpResponse


from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle
)


import uuid

from django.core.mail import send_mail
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.db import transaction

from orders.models import Order
from .models import Payment
from .forms import MockPaymentForm


@login_required
def payment_page(request, order_id):

    if request.user.role != "CUSTOMER":
        messages.error(request, "Only customers can make payments.")
        return redirect("home")

    order = get_object_or_404(
        Order,
        id=order_id,
        customer=request.user
    )

    if order.status == Order.Status.CANCELLED:
        messages.error(request, "Cancelled orders cannot be paid.")
        return redirect("order_detail", order_id=order.id)

    payment = order.payments.filter(
        status=Payment.Status.SUCCESS
    ).first()

    if payment:
        messages.info(request, "This order has already been paid.")
        return redirect("order_detail", order_id=order.id)

    form = MockPaymentForm()

    return render(
        request,
        "payments/payment_page.html",
        {
            "order": order,
            "form": form
        }
    )


@login_required
@require_POST
def process_mock_payment(request, order_id):

    if request.user.role != "CUSTOMER":
        messages.error(request, "Only customers can make payments.")
        return redirect("home")

    with transaction.atomic():

        order = get_object_or_404(
            Order.objects.select_for_update(),
            id=order_id,
            customer=request.user
        )

        if order.status == Order.Status.CANCELLED:
            messages.error(request, "Cancelled orders cannot be paid.")
            return redirect("order_detail", order_id=order.id)

        if order.payments.filter(status=Payment.Status.SUCCESS).exists():
            messages.info(request, "This order has already been paid.")
            return redirect("order_detail", order_id=order.id)

        form = MockPaymentForm(request.POST)

        if not form.is_valid():
            messages.error(request, "Please select a valid payment method.")
            return redirect("payment_page", order_id=order.id)

        payment_method = form.cleaned_data["payment_method"]
        payment_result = form.cleaned_data["payment_result"]

        payment = Payment.objects.create(
            order=order,
            amount=order.total_amount,
            payment_method=payment_method,
            status=Payment.Status.PENDING
        )

        payment.transaction_reference = (
            f"BETAGERI-MOCK-{uuid.uuid4().hex[:12].upper()}"
        )

        payment.status = payment_result

        payment.save(
            update_fields=["transaction_reference", "status", "updated_at"]
        )

    if payment.status == Payment.Status.SUCCESS:

        subject = f"Betageri Payment Receipt - Order #{order.id}"

        message = f"""Dear {order.full_name},

Thank you for shopping with Betageri!

Your payment has been completed successfully.

Payment Details:

Order Number: #{order.id}
Transaction Reference: {payment.transaction_reference}
Payment Method: {payment.get_payment_method_display()}
Amount Paid: Rs. {payment.amount}
Payment Status: Successful

Thank you for choosing Betageri.

Tradition Woven Into Every Thread.
BETAGERI
"""

        try:
            email_sent = send_mail(
                subject,
                message,
                None,
                [order.email],
                fail_silently=False
            )

            print("Payment receipt email result:", email_sent)

        except Exception as e:
            print("Payment receipt email error:", str(e))

        messages.success(
            request,
            "Mock payment completed successfully!"
        )

    else:
        messages.error(
            request,
            "Mock payment failed. Please try again."
        )

    return redirect("payment_success", payment_id=payment.id)


@login_required
def payment_success(request, payment_id):

    payment = get_object_or_404(
        Payment.objects.select_related("order"),
        id=payment_id,
        order__customer=request.user
    )

    return render(
        request,
        "payments/payment_success.html",
        {"payment": payment}
    )



@login_required
def download_payment_receipt(request, payment_id):

    payment = get_object_or_404(
        Payment.objects.select_related("order"),
        id=payment_id,
        order__customer=request.user,
        status=Payment.Status.SUCCESS
    )

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=25 * mm,
        leftMargin=25 * mm,
        topMargin=25 * mm,
        bottomMargin=25 * mm
    )

    styles = getSampleStyleSheet()
    elements = []

    elements.append(
        Paragraph("BETAGERI", styles["Title"])
    )

    elements.append(
        Paragraph(
            "Tradition Woven Into Every Thread.",
            styles["Normal"]
        )
    )

    elements.append(Spacer(1, 20))

    elements.append(
        Paragraph("PAYMENT RECEIPT", styles["Heading1"])
    )

    elements.append(Spacer(1, 15))

    receipt_data = [
        ["Order Number", f"#{payment.order.id}"],
        ["Customer Name", payment.order.full_name],
        ["Receipt Date", payment.created_at.strftime("%d %b %Y, %I:%M %p")],
        ["Transaction Reference", payment.transaction_reference],
        ["Payment Method", payment.get_payment_method_display()],
        ["Amount Paid", f"Rs. {payment.amount}"],
        ["Payment Status", payment.get_status_display()],
    ]

    receipt_table = Table(
        receipt_data,
        colWidths=[55 * mm, 100 * mm]
    )

    receipt_table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (0, -1), colors.whitesmoke),
            ("TEXTCOLOR", (0, 0), (-1, -1), colors.black),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("PADDING", (0, 0), (-1, -1), 10),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ])
    )

    elements.append(receipt_table)

    elements.append(Spacer(1, 25))

    elements.append(
        Paragraph(
            "Thank you for shopping with Betageri!",
            styles["Normal"]
        )
    )

    document.build(elements)

    pdf = buffer.getvalue()
    buffer.close()

    response = HttpResponse(
        pdf,
        content_type="application/pdf"
    )

    response["Content-Disposition"] = (
        f'attachment; filename="Betageri_Receipt_{payment.id}.pdf"'
    )

    return response

