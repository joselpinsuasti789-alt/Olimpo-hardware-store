
from django.conf import settings
from django.contrib.auth.models import AbstractUser, UserManager
from django.db import models


class OlimpoUserManager(UserManager):

    def create_superuser(self, username, email=None, password=None, **extra_fields):
        extra_fields.setdefault("account_type", "employee")
        extra_fields.setdefault("employee_role", "administrator")

        return super().create_superuser(
            username=username,
            email=email,
            password=password,
            **extra_fields,
        )


class User(AbstractUser):

    class AccountType(models.TextChoices):
        CUSTOMER = "customer", "Cliente"
        EMPLOYEE = "employee", "Empleado"

    class EmployeeRole(models.TextChoices):
        CASHIER = "cashier", "Cajero"
        ADVISOR = "advisor", "Asesor"
        MANAGER = "manager", "Gerente"
        ADMINISTRATOR = "administrator", "Administrador"

    email = models.EmailField(unique=True)

    account_type = models.CharField(
        max_length=10,
        choices=AccountType.choices,
        default=AccountType.CUSTOMER,
    )

    employee_role = models.CharField(
        max_length=20,
        choices=EmployeeRole.choices,
        blank=True,
    )

    objects = OlimpoUserManager()

    def __str__(self):
        return f"{self.username} ({self.get_account_type_display()})"

    @property
    def is_employee(self):
        return self.account_type == self.AccountType.EMPLOYEE

    @property
    def is_customer(self):
        return self.account_type == self.AccountType.CUSTOMER


class CustomerProfile(models.Model):

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="customer_profile",
    )

    phone = models.CharField(max_length=20, blank=True)
    address = models.CharField(max_length=250, blank=True)

    def __str__(self):
        return f"Cliente: {self.user.username}"


class EmployeeProfile(models.Model):

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="employee_profile",
    )

    employee_code = models.CharField(max_length=30, unique=True)
    hire_date = models.DateField(null=True, blank=True)

    def __str__(self):
        return f"Empleado: {self.user.username}"
