from django.test import TestCase

from .models import Product


class ProductModelTests(TestCase):
    def test_create_with_target_stock_saves_value(self):
        Product.objects.create(name="test item", stock=3, target_stock=10)
        product = Product.objects.get(name="test item")
        self.assertEqual(product.target_stock, 10)
