from django.test import TestCase
from django.urls import reverse

from .models import Wishlist
from accounts.models import User
from products.models import Category, Product
from sellers.models import SellerProfile


class WishlistTests(TestCase):
    def setUp(self):
        self.customer = User.objects.create_user(
            username="wishlist-user",
            password="testpass123",
            role=User.Role.CUSTOMER,
        )
        self.seller = SellerProfile.objects.create(
            user=User.objects.create_user(
                username="wishlist-seller",
                password="testpass123",
                role=User.Role.SELLER,
            ),
            store_name="Wishlist Store",
            city="Test City",
            is_verified=True,
        )
        self.category = Category.objects.create(name="Wishlist Category")
        self.product = Product.objects.create(
            seller=self.seller,
            category=self.category,
            name="Unavailable Saree",
            description="Test",
            fabric=Product.Fabric.COTTON,
            weave_type=Product.WeaveType.POWERLOOM,
            colour="Blue",
            price="100.00",
            stock=1,
            status=Product.Status.DRAFT,
            approval_status=Product.ApprovalStatus.PENDING,
        )
        self.client.login(username="wishlist-user", password="testpass123")

    def test_unavailable_product_cannot_be_added(self):
        response = self.client.post(
            reverse("add_to_wishlist", args=[self.product.id])
        )
        self.assertEqual(response.status_code, 404)
        self.assertFalse(
            Wishlist.objects.filter(
                customer=self.customer,
                product=self.product,
            ).exists()
        )
