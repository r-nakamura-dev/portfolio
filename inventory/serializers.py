from rest_framework import serializers

from .models import Product, Restock


class ProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = ["id", "name", "stock", "target_stock"]


class RestockSerializer(serializers.ModelSerializer):
    class Meta:
        model = Restock
        fields = ["id", "product", "quantity", "created_at"]
        read_only_fields = ["quantity"]

    def validate_product(self, product):
        if product.stock >= product.target_stock:
            raise serializers.ValidationError(
                "目標の数を満たしている商品は補充できません。"
            )
        return product
