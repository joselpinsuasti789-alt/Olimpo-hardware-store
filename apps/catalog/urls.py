
from django.urls import path

from . import views
from . import inventory_views


app_name = "catalog"


urlpatterns = [

    # ====================================
    # CATÁLOGO PARA CLIENTES
    # ====================================

    path(
        "catalogo/",
        views.product_list,
        name="product_list",
    ),

    path(
        "producto/<slug:slug>/",
        views.product_detail,
        name="product_detail",
    ),


    # ====================================
    # GESTIÓN DE PRODUCTOS
    # ====================================

    path(
        "gestion/productos/",
        views.employee_product_list,
        name="employee_product_list",
    ),

    path(
        "gestion/productos/nuevo/",
        views.employee_product_create,
        name="employee_product_create",
    ),

    path(
        "gestion/productos/<int:pk>/editar/",
        views.employee_product_update,
        name="employee_product_update",
    ),

    path(
        "gestion/productos/<int:pk>/eliminar/",
        views.employee_product_delete,
        name="employee_product_delete",
    ),


    # ====================================
    # GESTIÓN DE CATEGORÍAS
    # ====================================

    path(
        "gestion/categorias/",
        views.employee_category_list,
        name="employee_category_list",
    ),

    path(
        "gestion/categorias/nueva/",
        views.employee_category_create,
        name="employee_category_create",
    ),

    path(
        "gestion/categorias/<int:pk>/editar/",
        views.employee_category_update,
        name="employee_category_update",
    ),

    path(
        "gestion/categorias/<int:pk>/eliminar/",
        views.employee_category_delete,
        name="employee_category_delete",
    ),


    # ====================================
    # GESTIÓN DE INVENTARIO
    # ====================================

    path(
        "gestion/inventario/",
        inventory_views.inventory_list,
        name="inventory_list",
    ),

    path(
        "gestion/inventario/<int:pk>/ajustar/",
        inventory_views.inventory_stock_update,
        name="inventory_stock_update",
    ),

]
