
from functools import wraps

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.db.models import Q
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST

from .forms import (
    CustomerRegistrationForm,
    CustomerProfileForm,
    EmployeeCreateForm,
    EmployeeUpdateForm,
)

from .models import User, CustomerProfile, EmployeeProfile


# =====================================================
# PORTALES SEGÚN TIPO DE CUENTA
# =====================================================

def get_user_portal(user):
    """Devuelve el portal correspondiente al tipo de cuenta."""

    if user.is_employee:
        return "accounts:employee_dashboard"

    return "accounts:customer_dashboard"


# =====================================================
# AUTENTICACIÓN
# =====================================================

def handle_login(request, account_type, template_name, dashboard_url):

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

    return render(
        request,
        template_name,
        {"form": form},
    )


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


# =====================================================
# REGISTRO DE CLIENTES
# =====================================================

def customer_register(request):

    if request.user.is_authenticated:
        return redirect(get_user_portal(request.user))

    form = CustomerRegistrationForm(
        request.POST if request.method == "POST" else None
    )

    if request.method == "POST" and form.is_valid():

        user = form.save()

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


# =====================================================
# PORTAL DEL CLIENTE
# =====================================================

@login_required(login_url="accounts:customer_login")
def customer_dashboard(request):

    if not request.user.is_customer:
        return redirect("accounts:employee_dashboard")

    return render(
        request,
        "accounts/customer_dashboard.html",
    )


# =====================================================
# PERFIL DEL CLIENTE
# =====================================================

@login_required(login_url="accounts:customer_login")
def customer_profile(request):

    if not request.user.is_customer:
        return redirect("accounts:employee_dashboard")

    profile, created = CustomerProfile.objects.get_or_create(
        user=request.user
    )

    if request.method == "POST":

        form = CustomerProfileForm(
            request.POST,
            instance=request.user,
            profile=profile,
        )

        if form.is_valid():

            form.save()

            messages.success(
                request,
                "¡Tus datos personales se actualizaron correctamente!"
            )

            return redirect("accounts:customer_profile")

    else:

        form = CustomerProfileForm(
            instance=request.user,
            profile=profile,
        )

    return render(
        request,
        "accounts/customer_profile.html",
        {
            "form": form,
        },
    )


# =====================================================
# PORTAL DE EMPLEADOS
# =====================================================

@login_required(login_url="accounts:employee_login")
def employee_dashboard(request):

    if not request.user.is_employee:
        return redirect("accounts:customer_dashboard")

    return render(
        request,
        "accounts/employee_dashboard.html",
    )


# =====================================================
# CONTROL DE ACCESO A GESTIÓN DE PERSONAL
# =====================================================

def manager_or_admin_required(view_func):

    @login_required(login_url="accounts:employee_login")
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):

        if not request.user.is_employee:

            messages.error(
                request,
                "No tienes permiso para gestionar empleados."
            )

            return redirect("accounts:customer_dashboard")

        allowed_roles = [
            User.EmployeeRole.MANAGER,
            User.EmployeeRole.ADMINISTRATOR,
        ]

        if (
            not request.user.is_superuser
            and request.user.employee_role not in allowed_roles
        ):

            messages.error(
                request,
                "Tu cargo no tiene autorización para gestionar personal."
            )

            return redirect("accounts:employee_dashboard")

        return view_func(request, *args, **kwargs)

    return wrapper


# =====================================================
# LISTADO DE EMPLEADOS
# =====================================================

@manager_or_admin_required
def employee_list(request):
    """Consulta las cuentas de empleados registradas."""

    employees = (
        User.objects
        .filter(account_type=User.AccountType.EMPLOYEE)
        .select_related("employee_profile")
        .order_by("first_name", "last_name", "username")
    )

    search_query = request.GET.get("q", "").strip()

    if search_query:

        employees = employees.filter(
            Q(username__icontains=search_query)
            | Q(first_name__icontains=search_query)
            | Q(last_name__icontains=search_query)
            | Q(email__icontains=search_query)
            | Q(employee_profile__employee_code__icontains=search_query)
        )

    context = {
        "employees": employees,
        "search_query": search_query,
        "total_employees": employees.count(),
        "active_employees": employees.filter(is_active=True).count(),
        "inactive_employees": employees.filter(is_active=False).count(),
    }

    return render(
        request,
        "accounts/management/employee_list.html",
        context,
    )


# =====================================================
# REGISTRO DE EMPLEADOS
# =====================================================

@manager_or_admin_required
def employee_create(request):
    """Registra una nueva cuenta de empleado."""

    if request.method == "POST":

        form = EmployeeCreateForm(
            request.POST,
            actor=request.user,
        )

        if form.is_valid():

            employee = form.save()

            messages.success(
                request,
                f"El empleado {employee.username} "
                "fue registrado correctamente."
            )

            return redirect("accounts:employee_list")

    else:

        form = EmployeeCreateForm(
            actor=request.user,
        )

    return render(
        request,
        "accounts/management/employee_form.html",
        {
            "form": form,
            "page_title": "Registrar empleado",
            "button_text": "REGISTRAR EMPLEADO",
            "is_creation": True,
        },
    )


# =====================================================
# MODIFICACIÓN DE EMPLEADOS
# =====================================================

@manager_or_admin_required
def employee_update(request, pk):
    """Modifica datos, cargo y estado de una cuenta de empleado."""

    employee = get_object_or_404(
        User,
        pk=pk,
        account_type=User.AccountType.EMPLOYEE,
    )

    # Un gerente no puede modificar cuentas de superusuario
    # ni cuentas que tengan el cargo de administrador.
    if not request.user.is_superuser and (
        employee.is_superuser
        or employee.employee_role == User.EmployeeRole.ADMINISTRATOR
    ):

        messages.error(
            request,
            "No tienes autorización para modificar esta cuenta."
        )

        return redirect("accounts:employee_list")

    profile = EmployeeProfile.objects.filter(
        user=employee
    ).first()

    if request.method == "POST":

        form = EmployeeUpdateForm(
            request.POST,
            instance=employee,
            actor=request.user,
            profile=profile,
        )

        if form.is_valid():

            # Evitar que un empleado desactive su propia cuenta.
            if (
                employee.pk == request.user.pk
                and not form.cleaned_data["is_active"]
            ):

                form.add_error(
                    "is_active",
                    "No puedes desactivar tu propia cuenta."
                )

            else:

                updated_employee = form.save()

                messages.success(
                    request,
                    f"Los datos de {updated_employee.username} "
                    "fueron actualizados correctamente."
                )

                return redirect("accounts:employee_list")

    else:

        form = EmployeeUpdateForm(
            instance=employee,
            actor=request.user,
            profile=profile,
        )

    return render(
        request,
        "accounts/management/employee_form.html",
        {
            "form": form,
            "page_title": "Modificar empleado",
            "button_text": "GUARDAR CAMBIOS",
            "employee": employee,
            "is_creation": False,
        },
    )


# =====================================================
# CIERRE DE SESIÓN
# =====================================================

@require_POST
def logout_view(request):

    logout(request)

    messages.info(
        request,
        "Has cerrado tu sesión correctamente."
    )

    return redirect("core:home")
