from django.test import TestCase
from django.urls import reverse

from .models import CustomerAddress, User


class CustomerAddressTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="customer",
            password="testpass123",
            role=User.Role.CUSTOMER,
        )
        self.client.login(username="customer", password="testpass123")

    def test_deleting_default_address_assigns_another_default(self):
        first = CustomerAddress.objects.create(
            customer=self.user,
            full_name="First",
            phone_number="1234567890",
            address_line="Line 1",
            city="City",
            state="State",
            pincode="123456",
            is_default=True,
        )
        second = CustomerAddress.objects.create(
            customer=self.user,
            full_name="Second",
            phone_number="1234567890",
            address_line="Line 2",
            city="City",
            state="State",
            pincode="123456",
        )

        response = self.client.post(
            reverse("delete_address", args=[first.id])
        )

        self.assertEqual(response.status_code, 302)
        second.refresh_from_db()
        self.assertTrue(second.is_default)
