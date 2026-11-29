
from django.urls import path
from . import views


app_name = "accounts"


urlpatterns = [

    # ====================================
    # ACCESO Y REGISTRO DE CLIENTES
    # ====================================

    path(
        "acceso/cliente/",
        views.customer_login,
        name="customer_login",
    ),

    path(
        "registro/cliente/",
        views.customer_register,
        name="customer_register",
    ),

    # ====================================
    # ACCESO DE EMPLEADOS
    # ====================================

    path(
        "acceso/empleado/",
        views.employee_login,
        name="employee_login",
    ),

    # ====================================
    # PORTALES PRIVADOS
    # ====================================

    path(
        "cliente/portal/",
        views.customer_dashboard,
        name="customer_dashboard",
    ),

    path(
        "cliente/perfil/",
        views.customer_profile,
        name="customer_profile",
    ),

    path(
        "equipo/portal/",
        views.employee_dashboard,
        name="employee_dashboard",
    ),

    # ====================================
    # GESTIÓN DE PERSONAL
    # ====================================

    path(
        "equipo/gestion/empleados/",
        views.employee_list,
        name="employee_list",
    ),

    path(
        "equipo/gestion/empleados/nuevo/",
        views.employee_create,
        name="employee_create",
    ),

    path(
        "equipo/gestion/empleados/<int:pk>/editar/",
        views.employee_update,
        name="employee_update",
    ),

    # ====================================
    # CIERRE DE SESIÓN
    # ====================================

    path(
        "cerrar-sesion/",
        views.logout_view,
        name="logout",
    ),

]
