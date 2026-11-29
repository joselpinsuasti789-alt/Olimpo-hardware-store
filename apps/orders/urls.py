
from django.urls import path

from . import views


app_name = "orders"

urlpatterns = [
    # Carrito de compras
    path("carrito/", views.cart_view, name="cart"),
    path("agregar/<int:product_id>/", views.add_to_cart, name="add_to_cart"),
    path("actualizar/", views.update_cart, name="update_cart"),
    path("eliminar/<int:product_id>/", views.remove_from_cart, name="remove_from_cart"),

    # Finalizar compra
    path("finalizar/", views.checkout_view, name="checkout"),

    # Pedidos del cliente
    path("pedidos/", views.order_history, name="order_history"),
    path("pedidos/<int:pk>/", views.order_detail, name="order_detail"),

    # Gestión administrativa de pedidos
    path(
        "gestion/pedidos/",
        views.employee_order_list,
        name="employee_order_list",
    ),
    path(
        "gestion/pedidos/<int:pk>/",
        views.employee_order_detail,
        name="employee_order_detail",
    ),
    path(
        "gestion/pedidos/<int:pk>/estado/",
        views.employee_order_update_status,
        name="employee_order_update_status",
    ),
]
