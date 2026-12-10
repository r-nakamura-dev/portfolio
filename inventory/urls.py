from django.urls import path

from . import views

app_name = "inventory"

urlpatterns = [
    path("products/", views.ProductList.as_view(), name="product_list"),
    path(
        "products/out-of-stock/",
        views.ProductOutOfStockList.as_view(),
        name="product_out_of_stock",
    ),
    path("products/<int:pk>/", views.ProductDetail.as_view(), name="product_detail"),
    path("restocks/", views.RestockList.as_view(), name="restock_list"),
]
