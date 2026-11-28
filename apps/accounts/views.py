
from functools import wraps

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.shortcuts import render, redirect
from django.views.decorators.http import require_POST

from .forms import CustomerRegistrationForm
from .models import User


def get_user_portal(user):
    """Devuelve el portal correspondiente al tipo de cuenta."""
    if user.is_employee:
        return "accounts:employee_dashboard"

    return "accounts:customer_dashboard"


def handle_login(request, account_type, template_name, dashboard_url):
    """Gestiona los inicios de sesión separados por tipo de cuenta."""

    if request.user.is_authenticated:
        return redirect(get_user_portal(request.user))

    form = AuthenticationForm(
        request,
        data=request.POST if request.method == "POST" else None,
    )

    form.fields["username"].label = "Nombre de usuario"
    form.fields["password"].label = "Contraseña"

    if request.method == "POST" and form.is_valid():

        user = form.get_user()

        if user.account_type != account_type:
            form.add_error(
                None,
                "Esta cuenta no tiene permiso para utilizar este acceso."
            )

        else:
            login(request, user)
            return redirect(dashboard_url)

    return render(request, template_name, {"form": form})


def customer_login(request):
    return handle_login(
        request=request,
        account_type=User.AccountType.CUSTOMER,
        template_name="accounts/customer_login.html",
        dashboard_url="accounts:customer_dashboard",
    )


def employee_login(request):
    return handle_login(
        request=request,
        account_type=User.AccountType.EMPLOYEE,
        template_name="accounts/employee_login.html",
        dashboard_url="accounts:employee_dashboard",
    )


def customer_register(request):

    if request.user.is_authenticated:
        return redirect(get_user_portal(request.user))

    form = CustomerRegistrationForm(
        request.POST if request.method == "POST" else None
    )

    if request.method == "POST" and form.is_valid():

        user = form.save()

        # Iniciar sesión automáticamente después del registro.
        login(
            request,
            user,
            backend="django.contrib.auth.backends.ModelBackend",
        )

        messages.success(
            request,
            "¡Tu cuenta OLIMPO ha sido creada correctamente!"
        )

        return redirect("accounts:customer_dashboard")

    return render(
        request,
        "accounts/customer_register.html",
        {"form": form},
    )


@login_required(login_url="accounts:customer_login")
def customer_dashboard(request):

    if not request.user.is_customer:
        return redirect("accounts:employee_dashboard")

    return render(
        request,
        "accounts/customer_dashboard.html",
    )


@login_required(login_url="accounts:employee_login")
def employee_dashboard(request):

    if not request.user.is_employee:
        return redirect("accounts:customer_dashboard")

    return render(
        request,
        "accounts/employee_dashboard.html",
    )


@require_POST
def logout_view(request):

    logout(request)

    messages.info(request, "Has cerrado tu sesión correctamente.")

    return redirect("core:home")
