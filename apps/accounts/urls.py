
from django.urls import path
from . import views

app_name = "accounts"

urlpatterns = [
    # Acceso y registro de clientes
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

    # Acceso de empleados
    path(
        "acceso/empleado/",
        views.employee_login,
        name="employee_login",
    ),

    # Portales privados
    path(
        "cliente/portal/",
        views.customer_dashboard,
        name="customer_dashboard",
    ),

    path(
        "equipo/portal/",
        views.employee_dashboard,
        name="employee_dashboard",
    ),

    # Cierre de sesión
    path(
        "cerrar-sesion/",
        views.logout_view,
        name="logout",
    ),
]
