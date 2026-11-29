
from django.test import TestCase
from django.urls import reverse

from .models import User, CustomerProfile, EmployeeProfile


# =====================================================
# PRUEBAS DE REGISTRO Y AUTENTICACIÓN
# =====================================================

class CustomerAccountTests(TestCase):

    def setUp(self):

        self.customer = User.objects.create_user(
            username="cliente_prueba",
            email="cliente@olimpo.test",
            password="OlimpoCliente#2026Secure",
            account_type=User.AccountType.CUSTOMER,
        )

    def test_customer_registration_creates_user_and_profile(self):
        """El registro crea la cuenta y su perfil de cliente."""

        response = self.client.post(
            reverse("accounts:customer_register"),
            {
                "username": "nuevo_cliente",
                "first_name": "Carlos",
                "last_name": "Prueba",
                "email": "nuevo@olimpo.test",
                "phone": "3001234567",
                "address": "Dirección de prueba",
                "password1": "OlimpoRegistro#2026Secure",
                "password2": "OlimpoRegistro#2026Secure",
            },
        )

        self.assertEqual(response.status_code, 302)

        user = User.objects.get(username="nuevo_cliente")

        self.assertEqual(
            user.account_type,
            User.AccountType.CUSTOMER,
        )

        self.assertTrue(
            CustomerProfile.objects.filter(
                user=user,
                phone="3001234567",
                address="Dirección de prueba",
            ).exists()
        )

    def test_customer_can_login(self):
        """El cliente puede ingresar por su acceso correspondiente."""

        response = self.client.post(
            reverse("accounts:customer_login"),
            {
                "username": "cliente_prueba",
                "password": "OlimpoCliente#2026Secure",
            },
        )

        self.assertEqual(response.status_code, 302)

        self.assertEqual(
            response.url,
            reverse("accounts:customer_dashboard"),
        )

        self.assertIn(
            "_auth_user_id",
            self.client.session,
        )

    def test_customer_cannot_login_through_employee_access(self):
        """Una cuenta de cliente no puede usar el acceso de empleados."""

        response = self.client.post(
            reverse("accounts:employee_login"),
            {
                "username": "cliente_prueba",
                "password": "OlimpoCliente#2026Secure",
            },
        )

        self.assertEqual(response.status_code, 200)

        self.assertFalse(
            self.client.session.get("_auth_user_id")
        )

        self.assertTrue(
            response.context["form"].non_field_errors()
        )


# =====================================================
# PRUEBAS DEL PERFIL DEL CLIENTE
# =====================================================

class CustomerProfileTests(TestCase):

    def setUp(self):

        self.customer = User.objects.create_user(
            username="perfil_cliente",
            first_name="Juan",
            last_name="Prueba",
            email="perfil@olimpo.test",
            password="OlimpoPerfil#2026Secure",
            account_type=User.AccountType.CUSTOMER,
        )

        self.profile = CustomerProfile.objects.create(
            user=self.customer,
            phone="3001112233",
            address="Dirección anterior",
        )

        self.client.force_login(self.customer)

    def test_customer_can_open_profile(self):
        """El cliente puede consultar su perfil."""

        response = self.client.get(
            reverse("accounts:customer_profile")
        )

        self.assertEqual(response.status_code, 200)

        self.assertContains(response, "Juan")
        self.assertContains(response, "Dirección anterior")

    def test_customer_can_update_profile(self):
        """Los cambios del perfil quedan guardados."""

        response = self.client.post(
            reverse("accounts:customer_profile"),
            {
                "first_name": "Carlos",
                "last_name": "Actualizado",
                "email": "actualizado@olimpo.test",
                "phone": "3109876543",
                "address": "Nueva dirección de entrega",
            },
        )

        self.assertEqual(response.status_code, 302)

        self.customer.refresh_from_db()
        self.profile.refresh_from_db()

        self.assertEqual(
            self.customer.first_name,
            "Carlos",
        )

        self.assertEqual(
            self.customer.last_name,
            "Actualizado",
        )

        self.assertEqual(
            self.customer.email,
            "actualizado@olimpo.test",
        )

        self.assertEqual(
            self.profile.phone,
            "3109876543",
        )

        self.assertEqual(
            self.profile.address,
            "Nueva dirección de entrega",
        )

    def test_employee_cannot_open_customer_profile(self):
        """Un empleado no puede modificar el perfil de un cliente."""

        employee = User.objects.create_user(
            username="empleado_perfil",
            email="empleado@olimpo.test",
            password="OlimpoEmpleado#2026Secure",
            account_type=User.AccountType.EMPLOYEE,
            employee_role=User.EmployeeRole.CASHIER,
        )

        self.client.force_login(employee)

        response = self.client.get(
            reverse("accounts:customer_profile")
        )

        self.assertEqual(response.status_code, 302)

        self.assertEqual(
            response.url,
            reverse("accounts:employee_dashboard"),
        )


# =====================================================
# PRUEBAS DE GESTIÓN DE PERSONAL
# =====================================================

class EmployeeManagementTests(TestCase):

    def setUp(self):

        self.manager = User.objects.create_user(
            username="gerente_prueba",
            email="gerente@olimpo.test",
            password="OlimpoGerente#2026Secure",
            account_type=User.AccountType.EMPLOYEE,
            employee_role=User.EmployeeRole.MANAGER,
        )

        self.cashier = User.objects.create_user(
            username="cajero_prueba",
            email="cajero@olimpo.test",
            password="OlimpoCajero#2026Secure",
            account_type=User.AccountType.EMPLOYEE,
            employee_role=User.EmployeeRole.CASHIER,
        )

        self.customer = User.objects.create_user(
            username="cliente_personal",
            email="cliente.personal@olimpo.test",
            password="OlimpoCliente#2026Secure",
            account_type=User.AccountType.CUSTOMER,
        )

    def test_manager_can_open_employee_list(self):
        """El gerente puede consultar el listado de personal."""

        self.client.force_login(self.manager)

        response = self.client.get(
            reverse("accounts:employee_list")
        )

        self.assertEqual(response.status_code, 200)

        self.assertContains(response, "cajero_prueba")

    def test_cashier_cannot_manage_employees(self):
        """Un cajero no tiene acceso a la gestión de personal."""

        self.client.force_login(self.cashier)

        response = self.client.get(
            reverse("accounts:employee_list")
        )

        self.assertEqual(response.status_code, 302)

        self.assertEqual(
            response.url,
            reverse("accounts:employee_dashboard"),
        )

    def test_customer_cannot_manage_employees(self):
        """Un cliente no puede acceder a la gestión de personal."""

        self.client.force_login(self.customer)

        response = self.client.get(
            reverse("accounts:employee_list")
        )

        self.assertEqual(response.status_code, 302)

        self.assertEqual(
            response.url,
            reverse("accounts:customer_dashboard"),
        )

    def test_manager_can_create_employee(self):
        """El gerente puede registrar empleados con cargos permitidos."""

        self.client.force_login(self.manager)

        response = self.client.post(
            reverse("accounts:employee_create"),
            {
                "username": "nuevo_cajero",
                "first_name": "Andrés",
                "last_name": "Empleado",
                "email": "nuevo.cajero@olimpo.test",
                "employee_code": "EMP-TEST-001",
                "hire_date": "2026-11-29",
                "employee_role": User.EmployeeRole.CASHIER,
                "password1": "OlimpoNuevo#2026Secure",
                "password2": "OlimpoNuevo#2026Secure",
                "is_active": "on",
            },
        )

        self.assertEqual(response.status_code, 302)

        employee = User.objects.get(
            username="nuevo_cajero"
        )

        self.assertEqual(
            employee.account_type,
            User.AccountType.EMPLOYEE,
        )

        self.assertEqual(
            employee.employee_role,
            User.EmployeeRole.CASHIER,
        )

        self.assertTrue(
            employee.employee_profile.employee_code,
            "EMP-TEST-001",
        )

    def test_manager_cannot_create_administrator(self):
        """Un gerente no puede registrar cuentas de administrador."""

        self.client.force_login(self.manager)

        response = self.client.post(
            reverse("accounts:employee_create"),
            {
                "username": "nuevo_admin",
                "first_name": "Nuevo",
                "last_name": "Administrador",
                "email": "nuevo.admin@olimpo.test",
                "employee_code": "EMP-TEST-002",
                "hire_date": "",
                "employee_role": User.EmployeeRole.ADMINISTRATOR,
                "password1": "OlimpoAdmin#2026Secure",
                "password2": "OlimpoAdmin#2026Secure",
                "is_active": "on",
            },
        )

        self.assertEqual(response.status_code, 200)

        self.assertFalse(
            User.objects.filter(
                username="nuevo_admin"
            ).exists()
        )

    def test_employee_cannot_open_employee_management(self):
        """Las cuentas de empleados sin permiso son rechazadas."""

        self.client.force_login(self.cashier)

        response = self.client.get(
            reverse("accounts:employee_create")
        )

        self.assertEqual(response.status_code, 302)
