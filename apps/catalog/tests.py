
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import User

from .models import Category, Product


# =====================================================
# DATOS DE PRUEBA COMPARTIDOS
# =====================================================

class CatalogTestDataMixin:

    def setUp(self):
        super().setUp()

        self.customer = User.objects.create_user(
            username="cliente_catalogo",
            email="cliente.catalogo@olimpo.test",
            password="OlimpoCliente#2026Secure",
            account_type=User.AccountType.CUSTOMER,
        )

        self.cashier = User.objects.create_user(
            username="cajero_catalogo",
            email="cajero.catalogo@olimpo.test",
            password="OlimpoCajero#2026Secure",
            account_type=User.AccountType.EMPLOYEE,
            employee_role=User.EmployeeRole.CASHIER,
        )

        self.manager = User.objects.create_user(
            username="gerente_catalogo",
            email="gerente.catalogo@olimpo.test",
            password="OlimpoGerente#2026Secure",
            account_type=User.AccountType.EMPLOYEE,
            employee_role=User.EmployeeRole.MANAGER,
        )

        self.category = Category.objects.create(
            name="Tarjetas gráficas de prueba",
            is_active=True,
        )

        self.product = Product.objects.create(
            sku="GPU-TEST-001",
            name="NVIDIA RTX de prueba",
            brand="NVIDIA",
            category=self.category,
            short_description="Tarjeta gráfica para pruebas.",
            description="Producto de prueba para el catálogo OLIMPO.",
            price=Decimal("1500000.00"),
            stock=10,
            specifications={
                "Memoria": "8 GB",
                "Fabricante": "NVIDIA",
            },
            is_published=True,
        )

        self.unrelated_category = Category.objects.create(
            name="Procesadores de prueba",
            is_active=True,
        )

        self.other_product = Product.objects.create(
            sku="CPU-TEST-001",
            name="AMD Ryzen de prueba",
            brand="AMD",
            category=self.unrelated_category,
            short_description="Procesador para pruebas.",
            description="Producto de prueba de procesadores.",
            price=Decimal("900000.00"),
            stock=5,
            specifications={},
            is_published=True,
        )


# =====================================================
# PRUEBAS DEL CATÁLOGO PARA CLIENTES
# =====================================================

class CustomerCatalogTests(CatalogTestDataMixin, TestCase):

    def setUp(self):
        super().setUp()
        self.client.force_login(self.customer)

    def test_customer_can_access_catalog(self):
        """El cliente autenticado puede consultar el catálogo."""

        response = self.client.get(
            reverse("catalog:product_list")
        )

        self.assertEqual(response.status_code, 200)

        self.assertContains(
            response,
            "NVIDIA RTX de prueba",
        )

    def test_anonymous_user_is_redirected_to_login(self):
        """Un visitante debe iniciar sesión para ver el catálogo."""

        self.client.logout()

        response = self.client.get(
            reverse("catalog:product_list")
        )

        self.assertEqual(response.status_code, 302)

        self.assertRedirects(
            response,
            reverse("accounts:customer_login")
            + "?next="
            + reverse("catalog:product_list"),
        )

    def test_employee_cannot_use_customer_catalog(self):
        """Un empleado es redirigido a su portal."""

        self.client.force_login(self.cashier)

        response = self.client.get(
            reverse("catalog:product_list")
        )

        self.assertEqual(response.status_code, 302)

        self.assertRedirects(
            response,
            reverse("accounts:employee_dashboard"),
        )

    def test_catalog_search_by_product_name(self):
        """El buscador encuentra productos por nombre."""

        response = self.client.get(
            reverse("catalog:product_list"),
            {"q": "NVIDIA RTX"},
        )

        self.assertEqual(response.status_code, 200)

        products = list(response.context["products"])

        self.assertEqual(len(products), 1)

        self.assertEqual(
            products[0].name,
            "NVIDIA RTX de prueba",
        )

    def test_catalog_search_by_brand(self):
        """El buscador encuentra productos por marca."""

        response = self.client.get(
            reverse("catalog:product_list"),
            {"q": "AMD"},
        )

        products = list(response.context["products"])

        self.assertEqual(len(products), 1)

        self.assertEqual(
            products[0].brand,
            "AMD",
        )

    def test_catalog_search_by_sku(self):
        """El buscador encuentra productos por referencia SKU."""

        response = self.client.get(
            reverse("catalog:product_list"),
            {"q": "GPU-TEST-001"},
        )

        products = list(response.context["products"])

        self.assertEqual(len(products), 1)

        self.assertEqual(
            products[0].sku,
            "GPU-TEST-001",
        )

    def test_customer_can_open_product_detail(self):
        """El cliente puede consultar la ficha de un producto publicado."""

        response = self.client.get(
            reverse(
                "catalog:product_detail",
                args=[self.product.slug],
            )
        )

        self.assertEqual(response.status_code, 200)

        self.assertContains(
            response,
            "NVIDIA RTX de prueba",
        )

    def test_unpublished_product_is_not_visible(self):
        """Los productos no publicados no aparecen en el catálogo."""

        self.product.is_published = False

        self.product.save()

        response = self.client.get(
            reverse("catalog:product_list")
        )

        self.assertNotContains(
            response,
            "NVIDIA RTX de prueba",
        )

    def test_unpublished_product_detail_returns_404(self):
        """Un producto no publicado no puede abrirse directamente."""

        self.product.is_published = False
        self.product.save()

        response = self.client.get(
            reverse(
                "catalog:product_detail",
                args=[self.product.slug],
            )
        )

        self.assertEqual(response.status_code, 404)

    def test_root_category_filter_includes_subcategories(self):
        """Una categoría principal muestra sus productos y los de sus subcategorías."""

        subcategory = Category.objects.create(
            name="GPU NVIDIA de prueba",
            parent=self.category,
            is_active=True,
        )

        subcategory_product = Product.objects.create(
            sku="GPU-TEST-002",
            name="GPU de subcategoría",
            brand="NVIDIA",
            category=subcategory,
            short_description="Producto de subcategoría.",
            description="Producto para comprobar filtros.",
            price=Decimal("1200000.00"),
            stock=4,
            specifications={},
            is_published=True,
        )

        response = self.client.get(
            reverse("catalog:product_list"),
            {
                "categoria": self.category.slug,
            },
        )

        self.assertEqual(response.status_code, 200)

        product_names = {
            product.name
            for product in response.context["products"]
        }

        self.assertIn(
            self.product.name,
            product_names,
        )

        self.assertIn(
            subcategory_product.name,
            product_names,
        )

        self.assertNotIn(
            self.other_product.name,
            product_names,
        )

    def test_inactive_category_products_are_not_visible(self):
        """Los productos de categorías inactivas no se muestran."""

        self.category.is_active = False
        self.category.save()

        response = self.client.get(
            reverse("catalog:product_list")
        )

        self.assertNotContains(
            response,
            "NVIDIA RTX de prueba",
        )


# =====================================================
# PRUEBAS DE ADMINISTRACIÓN DEL CATÁLOGO
# =====================================================

class EmployeeCatalogManagementTests(CatalogTestDataMixin, TestCase):

    def test_manager_can_access_product_management(self):
        """El gerente puede consultar la gestión de productos."""

        self.client.force_login(self.manager)

        response = self.client.get(
            reverse("catalog:employee_product_list")
        )

        self.assertEqual(response.status_code, 200)

        self.assertContains(
            response,
            "NVIDIA RTX de prueba",
        )

    def test_cashier_cannot_access_product_management(self):
        """El cajero no puede administrar productos."""

        self.client.force_login(self.cashier)

        response = self.client.get(
            reverse("catalog:employee_product_list")
        )

        self.assertEqual(response.status_code, 302)

        self.assertRedirects(
            response,
            reverse("accounts:employee_dashboard"),
        )

    def test_manager_can_access_category_management(self):
        """El gerente puede consultar las categorías."""

        self.client.force_login(self.manager)

        response = self.client.get(
            reverse("catalog:employee_category_list")
        )

        self.assertEqual(response.status_code, 200)

    def test_cashier_cannot_access_category_management(self):
        """El cajero no puede gestionar categorías."""

        self.client.force_login(self.cashier)

        response = self.client.get(
            reverse("catalog:employee_category_list")
        )

        self.assertEqual(response.status_code, 302)

        self.assertRedirects(
            response,
            reverse("accounts:employee_dashboard"),
        )


# =====================================================
# PRUEBAS DE INVENTARIO
# =====================================================

class InventoryManagementTests(CatalogTestDataMixin, TestCase):

    def test_manager_can_access_inventory(self):
        """El gerente puede consultar el inventario."""

        self.client.force_login(self.manager)

        response = self.client.get(
            reverse("catalog:inventory_list")
        )

        self.assertEqual(response.status_code, 200)

        self.assertContains(
            response,
            "NVIDIA RTX de prueba",
        )

    def test_cashier_cannot_access_inventory(self):
        """El cajero no puede consultar la gestión de inventario."""

        self.client.force_login(self.cashier)

        response = self.client.get(
            reverse("catalog:inventory_list")
        )

        self.assertEqual(response.status_code, 302)

        self.assertRedirects(
            response,
            reverse("accounts:employee_dashboard"),
        )

    def test_manager_can_update_product_stock(self):
        """El gerente puede modificar las existencias."""

        self.client.force_login(self.manager)

        response = self.client.post(
            reverse(
                "catalog:inventory_stock_update",
                args=[self.product.pk],
            ),
            {
                "stock": 25,
            },
        )

        self.assertEqual(response.status_code, 302)

        self.assertRedirects(
            response,
            reverse("catalog:inventory_list"),
        )

        self.product.refresh_from_db()

        self.assertEqual(
            self.product.stock,
            25,
        )

    def test_cashier_cannot_update_product_stock(self):
        """El cajero no puede cambiar las existencias."""

        self.client.force_login(self.cashier)

        response = self.client.post(
            reverse(
                "catalog:inventory_stock_update",
                args=[self.product.pk],
            ),
            {
                "stock": 50,
            },
        )

        self.assertEqual(response.status_code, 302)

        self.product.refresh_from_db()

        self.assertEqual(
            self.product.stock,
            10,
        )
