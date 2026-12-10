from django.db.models import ProtectedError
from rest_framework import generics
from rest_framework.exceptions import APIException

from .models import Product, Restock
from .serializers import ProductSerializer, RestockSerializer


class ProductDeleteWithRestockError(APIException):
    status_code = 409
    default_detail = "補充の記録がある商品は削除できません。"
    default_code = "product_delete_with_restock_error"


class ProductList(generics.ListCreateAPIView):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer


class ProductOutOfStockList(generics.ListAPIView):
    queryset = Product.objects.filter(stock=0)
    serializer_class = ProductSerializer


class ProductDetail(generics.RetrieveUpdateDestroyAPIView):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer

    def perform_destroy(self, instance):
        try:
            instance.delete()
        except ProtectedError:
            raise ProductDeleteWithRestockError()


class RestockList(generics.CreateAPIView):
    queryset = Restock.objects.all()
    serializer_class = RestockSerializer

    def perform_create(self, serializer):
        product = serializer.validated_data["product"]

        target_stock = product.target_stock
        stock = product.stock
        quantity = target_stock - stock

        serializer.save(quantity=quantity)

        product.stock += quantity
        product.save()
