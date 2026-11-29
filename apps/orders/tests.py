
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import User
from apps.catalog.models import Category, Product

from .models import Order, OrderItem


# =====================================================
# DATOS DE PRUEBA COMPARTIDOS
# =====================================================

class OrderTestDataMixin:

    def setUp(self):
        super().setUp()

        self.customer = User.objects.create_user(
            username="cliente_prueba",
            email="cliente@olimpo.test",
            password="TestPassword123!",
            account_type=User.AccountType.CUSTOMER,
        )

        self.other_customer = User.objects.create_user(
            username="otro_cliente",
            email="otro@olimpo.test",
            password="TestPassword123!",
            account_type=User.AccountType.CUSTOMER,
        )

        self.cashier = User.objects.create_user(
            username="cajero_prueba",
            email="cajero@olimpo.test",
            password="TestPassword123!",
            account_type=User.AccountType.EMPLOYEE,
            employee_role=User.EmployeeRole.CASHIER,
        )

        self.advisor = User.objects.create_user(
            username="asesor_prueba",
            email="asesor@olimpo.test",
            password="TestPassword123!",
            account_type=User.AccountType.EMPLOYEE,
            employee_role=User.EmployeeRole.ADVISOR,
        )

        self.manager = User.objects.create_user(
            username="gerente_prueba",
            email="gerente@olimpo.test",
            password="TestPassword123!",
            account_type=User.AccountType.EMPLOYEE,
            employee_role=User.EmployeeRole.MANAGER,
        )

        self.category = Category.objects.create(
            name="Categoría de prueba",
            is_active=True,
        )

        self.product = Product.objects.create(
            sku="GPU-TEST-001",
            name="Tarjeta gráfica de prueba",
            brand="NVIDIA",
            category=self.category,
            short_description="Producto para pruebas automatizadas.",
            description="Descripción del producto de prueba.",
            price=Decimal("1000000.00"),
            stock=5,
            is_published=True,
            specifications={},
        )

    def create_order(
        self,
        customer=None,
        quantity=1,
        status=Order.Status.CONFIRMED,
    ):

        customer = customer or self.customer

        unit_price = (
            self.product.discount_price
            if self.product.discount_price is not None
            else self.product.price
        )

        line_total = unit_price * quantity

        order = Order.objects.create(
            customer=customer,
            status=status,
            payment_status=Order.PaymentStatus.APPROVED,
            shipping_name="Cliente de prueba",
            shipping_phone="3000000000",
            shipping_address="Dirección de prueba",
            subtotal=line_total,
            shipping_cost=Decimal("0.00"),
            total=line_total,
        )

        OrderItem.objects.create(
            order=order,
            product=self.product,
            product_name=self.product.name,
            product_sku=self.product.sku,
            unit_price=unit_price,
            quantity=quantity,
            line_total=line_total,
        )

        return order


# =====================================================
# PRUEBAS DEL CLIENTE Y DEL CARRITO
# =====================================================

class CustomerOrderTests(OrderTestDataMixin, TestCase):

    def setUp(self):
        super().setUp()
        self.client.force_login(self.customer)

    def test_customer_can_add_product_to_cart(self):
        """El cliente puede agregar productos al carrito."""

        response = self.client.post(
            reverse(
                "orders:add_to_cart",
                args=[self.product.pk],
            ),
            {
                "quantity": 2,
            },
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            response.url,
            reverse("orders:cart"),
        )

        cart = self.client.session.get("olimpo_cart")

        self.assertEqual(
            cart[str(self.product.pk)],
            2,
        )

    def test_checkout_creates_order_and_decreases_stock(self):
        """La compra crea un pedido y descuenta el inventario."""

        self.client.post(
            reverse(
                "orders:add_to_cart",
                args=[self.product.pk],
            ),
            {
                "quantity": 2,
            },
        )

        response = self.client.post(
            reverse("orders:checkout"),
            {
                "shipping_name": "Cliente de prueba",
                "shipping_phone": "3000000000",
                "shipping_address": "Dirección de prueba",
            },
        )

        self.assertEqual(response.status_code, 302)

        order = Order.objects.get(
            customer=self.customer,
        )

        self.assertEqual(
            order.status,
            Order.Status.CONFIRMED,
        )

        self.assertEqual(
            order.payment_status,
            Order.PaymentStatus.APPROVED,
        )

        self.assertEqual(
            order.items.count(),
            1,
        )

        self.product.refresh_from_db()

        self.assertEqual(
            self.product.stock,
            3,
        )

    def test_checkout_rejects_insufficient_stock(self):
        """No se permite comprar más unidades que las disponibles."""

        session = self.client.session

        session["olimpo_cart"] = {
            str(self.product.pk): 10,
        }

        session.save()

        response = self.client.post(
            reverse("orders:checkout"),
            {
                "shipping_name": "Cliente de prueba",
                "shipping_phone": "3000000000",
                "shipping_address": "Dirección de prueba",
            },
        )

        self.assertEqual(response.status_code, 302)

        self.assertFalse(
            Order.objects.filter(
                customer=self.customer,
            ).exists()
        )

        self.product.refresh_from_db()

        self.assertEqual(
            self.product.stock,
            5,
        )

    def test_customer_cannot_view_another_customers_order(self):
        """Un cliente no puede consultar pedidos ajenos."""

        order = self.create_order(
            customer=self.other_customer,
        )

        response = self.client.get(
            reverse(
                "orders:order_detail",
                args=[order.pk],
            )
        )

        self.assertEqual(
            response.status_code,
            404,
        )

    def test_employee_cannot_access_customer_cart(self):
        """Los empleados no pueden utilizar el carrito de clientes."""

        self.client.force_login(self.cashier)

        response = self.client.get(
            reverse("orders:cart"),
        )

        self.assertEqual(
            response.status_code,
            302,
        )

        self.assertEqual(
            response.url,
            reverse("accounts:employee_dashboard"),
        )


# =====================================================
# PRUEBAS DE GESTIÓN ADMINISTRATIVA
# =====================================================

class EmployeeOrderTests(OrderTestDataMixin, TestCase):

    def test_cashier_can_view_orders(self):
        """El cajero puede consultar los pedidos."""

        self.create_order()

        self.client.force_login(self.cashier)

        response = self.client.get(
            reverse("orders:employee_order_list"),
        )

        self.assertEqual(
            response.status_code,
            200,
        )

    def test_advisor_can_view_orders(self):
        """El asesor puede consultar los pedidos."""

        self.create_order()

        self.client.force_login(self.advisor)

        response = self.client.get(
            reverse("orders:employee_order_list"),
        )

        self.assertEqual(
            response.status_code,
            200,
        )

    def test_customer_cannot_access_employee_order_management(self):
        """El cliente no puede acceder a la gestión administrativa."""

        self.client.force_login(self.customer)

        response = self.client.get(
            reverse("orders:employee_order_list"),
        )

        self.assertEqual(
            response.status_code,
            302,
        )

        self.assertEqual(
            response.url,
            reverse("accounts:customer_dashboard"),
        )

    def test_cashier_cannot_change_order_status(self):
        """El cajero no puede modificar los estados de pedidos."""

        order = self.create_order()

        self.client.force_login(self.cashier)

        response = self.client.post(
            reverse(
                "orders:employee_order_update_status",
                args=[order.pk],
            ),
            {
                "status": Order.Status.PREPARING,
            },
        )

        self.assertEqual(
            response.status_code,
            302,
        )

        order.refresh_from_db()

        self.assertEqual(
            order.status,
            Order.Status.CONFIRMED,
        )

        self.product.refresh_from_db()

        self.assertEqual(
            self.product.stock,
            5,
        )

    def test_manager_can_change_order_status(self):
        """El gerente puede actualizar los estados de pedidos."""

        order = self.create_order()

        self.client.force_login(self.manager)

        response = self.client.post(
            reverse(
                "orders:employee_order_update_status",
                args=[order.pk],
            ),
            {
                "status": Order.Status.PREPARING,
            },
        )

        self.assertEqual(
            response.status_code,
            302,
        )

        order.refresh_from_db()

        self.assertEqual(
            order.status,
            Order.Status.PREPARING,
        )

    def test_cancelling_order_returns_stock(self):
        """Cancelar un pedido devuelve sus unidades al inventario."""

        # Simular que las unidades ya fueron vendidas.
        self.product.stock = 3

        self.product.save(
            update_fields=["stock"],
        )

        order = self.create_order(
            quantity=2,
            status=Order.Status.PREPARING,
        )

        self.client.force_login(self.manager)

        self.client.post(
            reverse(
                "orders:employee_order_update_status",
                args=[order.pk],
            ),
            {
                "status": Order.Status.CANCELLED,
            },
        )

        order.refresh_from_db()
        self.product.refresh_from_db()

        self.assertEqual(
            order.status,
            Order.Status.CANCELLED,
        )

        self.assertEqual(
            self.product.stock,
            5,
        )

    def test_cancelled_order_cannot_return_stock_twice(self):
        """Un pedido cancelado no puede devolver stock dos veces."""

        self.product.stock = 3

        self.product.save(
            update_fields=["stock"],
        )

        order = self.create_order(
            quantity=2,
            status=Order.Status.CANCELLED,
        )

        self.client.force_login(self.manager)

        self.client.post(
            reverse(
                "orders:employee_order_update_status",
                args=[order.pk],
            ),
            {
                "status": Order.Status.CANCELLED,
            },
        )

        self.product.refresh_from_db()

        self.assertEqual(
            self.product.stock,
            3,
        )
