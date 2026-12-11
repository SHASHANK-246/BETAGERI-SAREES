from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model

from products.models import Category, Product
from sellers.models import SellerProfile


class CartViewTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="cart-seller",
            password="testpass123",
            role=get_user_model().Role.SELLER,
        )
        self.seller = SellerProfile.objects.create(
            user=self.user,
            store_name="Test Store",
            city="Test City",
            is_verified=True,
        )
        self.category = Category.objects.create(name="Silk")
        self.product = Product.objects.create(
            seller=self.seller,
            category=self.category,
            name="Test Saree",
            description="Test description",
            fabric=Product.Fabric.SILK,
            weave_type=Product.WeaveType.HANDLOOM,
            colour="Red",
            price="1500.00",
            stock=2,
            status=Product.Status.ACTIVE,
            approval_status=Product.ApprovalStatus.APPROVED,
        )

    def test_add_to_cart_requires_post(self):
        response = self.client.get(
            reverse("add_to_cart", args=[self.product.id])
        )
        self.assertEqual(response.status_code, 405)
        self.assertNotIn(str(self.product.id), self.client.session.get("cart", {}))

    def test_add_to_cart_respects_stock_limit(self):
        url = reverse("add_to_cart", args=[self.product.id])
        self.client.post(url)
        self.client.post(url)
        self.client.post(url)

        cart = self.client.session["cart"]
        self.assertEqual(cart[str(self.product.id)], 2)
