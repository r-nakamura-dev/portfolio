from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APITestCase

from .models import Product, Restock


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

    def test_list_includes_id(self):
        Product.objects.create(id=1, name="test item", stock=3, target_stock=10)

        response = self.client.get(self.url)
        data = response.json()

        self.assertEqual(data[0]["id"], 1)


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


class ProductCreateValidationTests(APITestCase):
    def setUp(self):
        self.url = reverse("inventory:product_list")
        self.valid_data = {"name": "test item", "stock": 1, "target_stock": 3}

    def test_create_with_empty_name_returns_400(self):
        self.valid_data["name"] = ""
        response = self.client.post(self.url, self.valid_data, format="json")

        self.assertEqual(response.status_code, 400)
        self.assertEqual(Product.objects.count(), 0)

    def test_create_with_21_char_name_returns_400(self):
        self.valid_data["name"] = "a" * 21
        response = self.client.post(self.url, self.valid_data, format="json")

        self.assertEqual(response.status_code, 400)
        self.assertEqual(Product.objects.count(), 0)

    def test_create_with_duplicate_name_returns_400(self):
        Product.objects.create(name="test item", stock=10, target_stock=100)
        response = self.client.post(self.url, self.valid_data, format="json")

        self.assertEqual(response.status_code, 400)
        self.assertEqual(Product.objects.count(), 1)

    def test_create_with_negative_stock_returns_400(self):
        self.valid_data["stock"] = -1
        response = self.client.post(self.url, self.valid_data, format="json")

        self.assertEqual(response.status_code, 400)
        self.assertEqual(Product.objects.count(), 0)

    def test_create_with_zero_target_stock_returns_400(self):
        self.valid_data["target_stock"] = 0
        response = self.client.post(self.url, self.valid_data, format="json")

        self.assertEqual(response.status_code, 400)
        self.assertEqual(Product.objects.count(), 0)


class ProductOutOfStockAPITests(APITestCase):
    def setUp(self):
        self.in_stock_product = Product.objects.create(
            name="test in stock item", stock=1, target_stock=10
        )
        self.zero_stock_product = Product.objects.create(
            name="test zero item", stock=0, target_stock=10
        )
        self.other_zero_stock_product = Product.objects.create(
            name="test other zero item", stock=0, target_stock=10
        )
        self.url = reverse("inventory:product_out_of_stock")

    def test_out_of_stock_returns_200(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

    def test_out_of_stock_includes_zero_stock_products(self):
        response = self.client.get(self.url)
        data = response.json()
        names = [item["name"] for item in data]

        self.assertEqual(len(data), 2)
        self.assertIn("test zero item", names)
        self.assertIn("test other zero item", names)

    def test_out_of_stock_excludes_in_stock_product(self):
        response = self.client.get(self.url)
        data = response.json()
        names = [item["name"] for item in data]

        self.assertNotIn("test in stock item", names)

    def test_out_of_stock_excludes_restocked_product(self):
        restock_url = reverse("inventory:restock_list")
        valid_data = {"product": self.zero_stock_product.pk}

        self.client.post(restock_url, valid_data, format="json")
        response = self.client.get(self.url)
        data = response.json()
        names = [item["name"] for item in data]

        self.assertNotIn("test zero item", names)


class ProductDetailAPITests(APITestCase):
    def setUp(self):
        self.other_product = Product.objects.create(
            name="test other item", stock=3, target_stock=12
        )
        self.product = Product.objects.create(
            name="test detail item", stock=12, target_stock=36
        )
        self.url = reverse("inventory:product_detail", kwargs={"pk": self.product.pk})

    def test_detail_returns_200(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

    def test_detail_returns_saved_values(self):
        response = self.client.get(self.url)
        data = response.json()

        self.assertEqual(data["id"], self.product.pk)
        self.assertEqual(data["name"], "test detail item")
        self.assertEqual(data["stock"], 12)
        self.assertEqual(data["target_stock"], 36)

    def test_detail_with_missing_id_returns_404(self):
        url = reverse("inventory:product_detail", kwargs={"pk": 100})
        response = self.client.get(url)

        self.assertEqual(response.status_code, 404)


class ProductUpdateAPITests(APITestCase):
    def setUp(self):
        self.other_product = Product.objects.create(
            name="test other item", stock=1, target_stock=10
        )
        self.product = Product.objects.create(
            name="test update item", stock=2, target_stock=20
        )
        self.new_stock = {"stock": 5}
        self.url = reverse("inventory:product_detail", kwargs={"pk": self.product.pk})

    def test_update_returns_200(self):
        response = self.client.patch(self.url, self.new_stock, format="json")

        self.assertEqual(response.status_code, 200)

    def test_update_saves_new_stock(self):
        self.client.patch(self.url, self.new_stock, format="json")

        product = Product.objects.get(name="test update item")
        self.assertEqual(product.pk, self.product.pk)
        self.assertEqual(product.stock, 5)
        self.assertEqual(product.target_stock, self.product.target_stock)

    def test_update_allows_stock_over_target_stock(self):
        over_stock = {"stock": 21}
        response = self.client.patch(self.url, over_stock, format="json")

        product = Product.objects.get(name="test update item")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(product.stock, 21)

    def test_update_with_missing_id_returns_404(self):
        url = reverse("inventory:product_detail", kwargs={"pk": 100})
        response = self.client.patch(url, self.new_stock, format="json")

        self.assertEqual(response.status_code, 404)


class ProductUpdateValidationTests(APITestCase):
    def setUp(self):
        self.other_product = Product.objects.create(
            name="test other item", stock=3, target_stock=12
        )
        self.product = Product.objects.create(
            name="test item", stock=12, target_stock=36
        )
        self.url = reverse("inventory:product_detail", kwargs={"pk": self.product.pk})

    def test_update_with_empty_name_returns_400(self):
        empty_name = {"name": ""}
        response = self.client.patch(self.url, empty_name, format="json")
        exists = Product.objects.filter(name="test item").exists()

        self.assertEqual(response.status_code, 400)
        self.assertTrue(exists)

    def test_update_with_21_char_name_returns_400(self):
        long_name = {"name": "a" * 21}
        response = self.client.patch(self.url, long_name, format="json")
        exists = Product.objects.filter(name="test item").exists()

        self.assertEqual(response.status_code, 400)
        self.assertTrue(exists)

    def test_update_with_duplicate_name_returns_400(self):
        duplicate_name = {"name": "test other item"}
        response = self.client.patch(self.url, duplicate_name, format="json")
        exists = Product.objects.filter(name="test item").exists()

        self.assertEqual(response.status_code, 400)
        self.assertTrue(exists)

    def test_update_with_own_name_returns_200(self):
        current_name = {"name": "test item", "stock": 10}
        response = self.client.patch(self.url, current_name, format="json")
        exists = Product.objects.filter(name="test item", stock=10).exists()

        self.assertEqual(response.status_code, 200)
        self.assertTrue(exists)

    def test_update_with_negative_stock_returns_400(self):
        negative_stock = {"stock": -1}
        response = self.client.patch(self.url, negative_stock, format="json")
        self.product.refresh_from_db()

        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.product.stock, 12)

    def test_update_with_zero_target_stock_returns_400(self):
        zero_target_stock = {"target_stock": 0}
        response = self.client.patch(self.url, zero_target_stock, format="json")
        self.product.refresh_from_db()

        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.product.target_stock, 36)


class ProductDeleteAPITests(APITestCase):
    def setUp(self):
        self.other_product = Product.objects.create(
            name="test other item", stock=1, target_stock=10
        )
        self.product = Product.objects.create(
            name="test delete item", stock=2, target_stock=20
        )
        self.url = reverse("inventory:product_detail", kwargs={"pk": self.product.pk})

    def test_delete_returns_204(self):
        response = self.client.delete(self.url)

        self.assertEqual(response.status_code, 204)

    def test_delete_removes_product(self):
        self.client.delete(self.url)
        exists = Product.objects.filter(name="test delete item").exists()
        other_exists = Product.objects.filter(name="test other item").exists()

        self.assertFalse(exists)
        self.assertTrue(other_exists)

    def test_delete_with_missing_id_returns_404(self):
        url = reverse("inventory:product_detail", kwargs={"pk": 100})
        response = self.client.delete(url)

        self.assertEqual(response.status_code, 404)


class ProductDeleteWithRestockTests(APITestCase):
    def setUp(self):
        self.product = Product.objects.create(
            name="test delete item", stock=2, target_stock=20
        )
        self.restock = Restock.objects.create(product=self.product, quantity=18)
        self.url = reverse("inventory:product_detail", kwargs={"pk": self.product.pk})

    def test_delete_with_restock_returns_409(self):
        response = self.client.delete(self.url)

        self.assertEqual(response.status_code, 409)

    def test_delete_with_restock_keeps_product(self):
        self.client.delete(self.url)
        exists = Product.objects.filter(name="test delete item").exists()

        self.assertTrue(exists)


class RestockCreateAPITests(APITestCase):
    def setUp(self):
        self.product = Product.objects.create(
            name="test product item", stock=3, target_stock=10
        )
        self.valid_data = {"product": self.product.pk}
        self.url = reverse("inventory:restock_list")

    def test_create_returns_201(self):
        response = self.client.post(self.url, self.valid_data, format="json")

        self.assertEqual(response.status_code, 201)

    def test_create_adds_one_restock(self):
        self.client.post(self.url, self.valid_data, format="json")

        self.assertEqual(Restock.objects.count(), 1)

    def test_create_sets_quantity_to_shortfall(self):
        self.client.post(self.url, self.valid_data, format="json")
        restock = Restock.objects.get(product=self.product.pk)

        self.assertEqual(restock.quantity, 7)

    def test_create_sets_stock_to_target_stock(self):
        self.client.post(self.url, self.valid_data, format="json")
        product = Product.objects.get(name="test product item")

        self.assertEqual(product.stock, 10)

    def test_create_with_stock_equal_to_target_stock_returns_400(self):
        product = Product.objects.create(
            name="test full item", stock=10, target_stock=10
        )
        valid_data = {"product": product.pk}

        response = self.client.post(self.url, valid_data, format="json")

        self.assertEqual(response.status_code, 400)

    def test_create_with_stock_over_target_stock_returns_400(self):
        product = Product.objects.create(
            name="test over item", stock=15, target_stock=10
        )
        valid_data = {"product": product.pk}

        response = self.client.post(self.url, valid_data, format="json")

        self.assertEqual(response.status_code, 400)

    def test_create_with_stock_over_target_stock_does_not_add_restock(self):
        product = Product.objects.create(
            name="test over item", stock=15, target_stock=10
        )
        valid_data = {"product": product.pk}

        self.client.post(self.url, valid_data, format="json")
        exists = Restock.objects.filter(product=product.pk).exists()

        self.assertFalse(exists)

    def test_create_with_stock_over_target_stock_keeps_stock(self):
        product = Product.objects.create(
            name="test over item", stock=15, target_stock=10
        )
        valid_data = {"product": product.pk}

        self.client.post(self.url, valid_data, format="json")
        saved_product = Product.objects.get(name="test over item")

        self.assertEqual(saved_product.stock, 15)
