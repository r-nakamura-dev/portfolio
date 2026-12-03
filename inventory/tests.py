from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APITestCase

from .models import Product


class ProductModelTests(TestCase):
    def test_create_with_target_stock_saves_value(self):
        Product.objects.create(name="test item", stock=3, target_stock=10)
        product = Product.objects.get(name="test item")
        self.assertEqual(product.target_stock, 10)


class ProductListAPITests(TestCase):
    def setUp(self):
        self.url = reverse("inventory:product_list")

    def test_list_returns_200(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

    def test_list_includes_created_product(self):
        Product.objects.create(name="test item", stock=3, target_stock=10)

        response = self.client.get(self.url)
        data = response.json()

        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["name"], "test item")
        self.assertEqual(data[0]["stock"], 3)
        self.assertEqual(data[0]["target_stock"], 10)


class ProductCreateAPITests(APITestCase):
    def setUp(self):
        self.url = reverse("inventory:product_list")
        self.valid_data = {"name": "test create item", "stock": 5, "target_stock": 15}

    def test_create_returns_201(self):
        response = self.client.post(self.url, self.valid_data, format="json")

        self.assertEqual(response.status_code, 201)

    def test_create_adds_one_product(self):
        self.client.post(self.url, self.valid_data, format="json")

        self.assertEqual(Product.objects.count(), 1)

    def test_create_saves_sent_values(self):
        self.client.post(self.url, self.valid_data, format="json")

        product = Product.objects.get(name="test create item")
        self.assertEqual(product.stock, 5)
        self.assertEqual(product.target_stock, 15)
