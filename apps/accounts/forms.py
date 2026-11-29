
from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import transaction

from .models import User, CustomerProfile, EmployeeProfile


# =====================================================
# REGISTRO DE CLIENTES
# =====================================================

class CustomerRegistrationForm(UserCreationForm):

    first_name = forms.CharField(
        label="Nombre",
        max_length=150,
    )

    last_name = forms.CharField(
        label="Apellido",
        max_length=150,
    )

    email = forms.EmailField(
        label="Correo electrónico",
    )

    phone = forms.CharField(
        label="Teléfono",
        max_length=20,
        required=False,
    )

    address = forms.CharField(
        label="Dirección",
        required=False,
        widget=forms.Textarea(attrs={"rows": 2}),
    )

    class Meta:
        model = User
        fields = (
            "username",
            "first_name",
            "last_name",
            "email",
        )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["username"].label = "Nombre de usuario"
        self.fields["password1"].label = "Contraseña"
        self.fields["password2"].label = "Confirmar contraseña"

        for field in self.fields.values():
            field.widget.attrs.update({
                "class": "auth-input",
            })

    def save(self, commit=True):

        with transaction.atomic():

            user = super().save(commit=False)

            user.account_type = User.AccountType.CUSTOMER
            user.employee_role = ""

            if commit:
                user.save()

                CustomerProfile.objects.create(
                    user=user,
                    phone=self.cleaned_data["phone"],
                    address=self.cleaned_data["address"],
                )

            return user


# =====================================================
# EDICIÓN DEL PERFIL DE CLIENTES
# =====================================================

class CustomerProfileForm(forms.ModelForm):

    phone = forms.CharField(
        label="Teléfono",
        max_length=20,
        required=False,
    )

    address = forms.CharField(
        label="Dirección de entrega",
        required=False,
        widget=forms.Textarea(attrs={"rows": 3}),
    )

    class Meta:
        model = User
        fields = (
            "first_name",
            "last_name",
            "email",
        )

        labels = {
            "first_name": "Nombre",
            "last_name": "Apellido",
            "email": "Correo electrónico",
        }

    def __init__(self, *args, profile=None, **kwargs):
        super().__init__(*args, **kwargs)

        self.profile = profile

        if profile:
            self.fields["phone"].initial = profile.phone
            self.fields["address"].initial = profile.address

        for field in self.fields.values():
            field.widget.attrs.update({
                "class": "auth-input",
            })

    def save(self, commit=True):

        user = super().save(commit=False)

        if commit:

            with transaction.atomic():

                user.save()

                profile = self.profile

                if profile is None:
                    profile, created = CustomerProfile.objects.get_or_create(
                        user=user
                    )

                profile.user = user
                profile.phone = self.cleaned_data["phone"]
                profile.address = self.cleaned_data["address"]

                profile.save()

        return user


# =====================================================
# REGISTRO DE EMPLEADOS
# =====================================================

class EmployeeCreateForm(forms.ModelForm):

    employee_code = forms.CharField(
        label="Código de empleado",
        max_length=30,
    )

    hire_date = forms.DateField(
        label="Fecha de contratación",
        required=False,
        widget=forms.DateInput(attrs={"type": "date"}),
    )

    password1 = forms.CharField(
        label="Contraseña",
        strip=False,
        widget=forms.PasswordInput,
    )

    password2 = forms.CharField(
        label="Confirmar contraseña",
        strip=False,
        widget=forms.PasswordInput,
    )

    class Meta:
        model = User
        fields = (
            "username",
            "first_name",
            "last_name",
            "email",
            "employee_role",
            "is_active",
        )

        labels = {
            "username": "Nombre de usuario",
            "first_name": "Nombre",
            "last_name": "Apellido",
            "email": "Correo electrónico",
            "employee_role": "Cargo",
            "is_active": "Cuenta activa",
        }

    def __init__(self, *args, actor=None, **kwargs):
        super().__init__(*args, **kwargs)

        self.actor = actor

        if actor and not actor.is_superuser:
            self.fields["employee_role"].choices = [
                choice
                for choice in User.EmployeeRole.choices
                if choice[0] != User.EmployeeRole.ADMINISTRATOR
            ]

        self.order_fields([
            "username",
            "first_name",
            "last_name",
            "email",
            "employee_code",
            "hire_date",
            "employee_role",
            "password1",
            "password2",
            "is_active",
        ])

    def clean_employee_code(self):

        code = self.cleaned_data["employee_code"].strip()

        if EmployeeProfile.objects.filter(
            employee_code=code
        ).exists():

            raise ValidationError(
                "Este código de empleado ya está registrado."
            )

        return code

    def clean_employee_role(self):

        role = self.cleaned_data["employee_role"]

        if (
            self.actor
            and not self.actor.is_superuser
            and role == User.EmployeeRole.ADMINISTRATOR
        ):

            raise ValidationError(
                "Solo un superusuario puede crear administradores."
            )

        return role

    def clean_password1(self):

        password = self.cleaned_data.get("password1")

        if password:
            validate_password(password, user=self.instance)

        return password

    def clean_password2(self):

        password1 = self.cleaned_data.get("password1")
        password2 = self.cleaned_data.get("password2")

        if password1 and password2 and password1 != password2:

            raise ValidationError(
                "Las contraseñas no coinciden."
            )

        return password2

    def save(self, commit=True):

        user = super().save(commit=False)

        user.account_type = User.AccountType.EMPLOYEE
        user.set_password(self.cleaned_data["password1"])

        if commit:

            with transaction.atomic():

                user.save()

                EmployeeProfile.objects.create(
                    user=user,
                    employee_code=self.cleaned_data["employee_code"],
                    hire_date=self.cleaned_data["hire_date"],
                )

        return user


# =====================================================
# EDICIÓN DE EMPLEADOS
# =====================================================

class EmployeeUpdateForm(forms.ModelForm):

    employee_code = forms.CharField(
        label="Código de empleado",
        max_length=30,
    )

    hire_date = forms.DateField(
        label="Fecha de contratación",
        required=False,
        widget=forms.DateInput(attrs={"type": "date"}),
    )

    class Meta:
        model = User
        fields = (
            "username",
            "first_name",
            "last_name",
            "email",
            "employee_role",
            "is_active",
        )

        labels = {
            "username": "Nombre de usuario",
            "first_name": "Nombre",
            "last_name": "Apellido",
            "email": "Correo electrónico",
            "employee_role": "Cargo",
            "is_active": "Cuenta activa",
        }

    def __init__(
        self,
        *args,
        actor=None,
        profile=None,
        **kwargs
    ):
        super().__init__(*args, **kwargs)

        self.actor = actor
        self.profile = profile

        if profile:
            self.fields["employee_code"].initial = profile.employee_code
            self.fields["hire_date"].initial = profile.hire_date

        elif self.instance.pk:
            self.fields["employee_code"].initial = (
                f"EMP-{self.instance.pk:05d}"
            )

        if actor and not actor.is_superuser:
            self.fields["employee_role"].choices = [
                choice
                for choice in User.EmployeeRole.choices
                if choice[0] != User.EmployeeRole.ADMINISTRATOR
            ]

        self.order_fields([
            "username",
            "first_name",
            "last_name",
            "email",
            "employee_code",
            "hire_date",
            "employee_role",
            "is_active",
        ])

    def clean_employee_code(self):

        code = self.cleaned_data["employee_code"].strip()

        existing_profiles = EmployeeProfile.objects.filter(
            employee_code=code
        ).exclude(user=self.instance)

        if existing_profiles.exists():

            raise ValidationError(
                "Este código pertenece a otro empleado."
            )

        return code

    def clean_employee_role(self):

        role = self.cleaned_data["employee_role"]

        if (
            self.actor
            and not self.actor.is_superuser
            and role == User.EmployeeRole.ADMINISTRATOR
        ):

            raise ValidationError(
                "No tienes autorización para asignar ese cargo."
            )

        return role

    def save(self, commit=True):

        user = super().save(commit=False)

        user.account_type = User.AccountType.EMPLOYEE

        if commit:

            with transaction.atomic():

                user.save()

                profile, created = EmployeeProfile.objects.get_or_create(
                    user=user,
                    defaults={
                        "employee_code": self.cleaned_data["employee_code"],
                        "hire_date": self.cleaned_data["hire_date"],
                    },
                )

                profile.employee_code = self.cleaned_data["employee_code"]
                profile.hire_date = self.cleaned_data["hire_date"]

                profile.save()

        return user
