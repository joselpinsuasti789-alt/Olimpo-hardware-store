
from functools import wraps
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Q
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST

from apps.catalog.models import Product
from .models import Order, OrderItem


CART_SESSION_KEY = "olimpo_cart"


# =====================================================
# CONTROL DE ACCESO PARA CLIENTES
# =====================================================

def customer_required(view_func):

    @login_required(login_url="accounts:customer_login")
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):

        if not request.user.is_customer:
            messages.error(
                request,
                "Esta sección está disponible para clientes."
            )
            return redirect("accounts:employee_dashboard")

        return view_func(request, *args, **kwargs)

    return wrapper


# =====================================================
# FUNCIONES DEL CARRITO
# =====================================================

def get_cart_items(request):
    """Obtiene los productos de la sesión y calcula sus valores."""

    session_cart = request.session.get(CART_SESSION_KEY, {})

    if not isinstance(session_cart, dict):
        session_cart = {}

    valid_cart = {}

    for product_id, quantity in session_cart.items():

        try:
            product_id = str(int(product_id))
            quantity = int(quantity)

        except (TypeError, ValueError):
            continue

        if quantity > 0:
            valid_cart[product_id] = quantity

    products = (
        Product.objects
        .filter(
            id__in=valid_cart.keys(),
            is_published=True,
            category__is_active=True,
        )
        .select_related("category")
    )

    cart_items = []
    subtotal = Decimal("0.00")

    for product in products:

        quantity = valid_cart[str(product.id)]

        unit_price = (
            product.discount_price
            if product.discount_price is not None
            else product.price
        )

        line_total = unit_price * quantity
        available = product.stock >= quantity and product.stock > 0

        cart_items.append({
            "product": product,
            "quantity": quantity,
            "unit_price": unit_price,
            "line_total": line_total,
            "available": available,
        })

        subtotal += line_total

    # Quitar de la sesión los productos que ya no están publicados.
    found_ids = {
        str(item["product"].id)
        for item in cart_items
    }

    cleaned_cart = {
        product_id: quantity
        for product_id, quantity in valid_cart.items()
        if product_id in found_ids
    }

    if cleaned_cart != session_cart:
        request.session[CART_SESSION_KEY] = cleaned_cart

    return cart_items, subtotal


@customer_required
def cart_view(request):

    cart_items, subtotal = get_cart_items(request)

    can_checkout = (
        bool(cart_items)
        and all(item["available"] for item in cart_items)
    )

    return render(
        request,
        "orders/cart.html",
        {
            "cart_items": cart_items,
            "subtotal": subtotal,
            "can_checkout": can_checkout,
        },
    )


@customer_required
def add_to_cart(request, product_id):

    if request.method != "POST":
        return redirect("catalog:product_list")

    product = get_object_or_404(
        Product,
        pk=product_id,
        is_published=True,
        category__is_active=True,
    )

    if product.stock <= 0:

        messages.error(
            request,
            "Este producto no tiene unidades disponibles."
        )

        return redirect(
            "catalog:product_detail",
            slug=product.slug,
        )

    try:
        quantity = int(request.POST.get("quantity", 1))

    except (TypeError, ValueError):
        quantity = 1

    if quantity < 1:
        quantity = 1

    cart = request.session.get(CART_SESSION_KEY, {})

    if not isinstance(cart, dict):
        cart = {}

    try:
        current_quantity = int(cart.get(str(product.id), 0))

    except (TypeError, ValueError):
        current_quantity = 0

    new_quantity = current_quantity + quantity

    if new_quantity > product.stock:

        new_quantity = product.stock

        messages.warning(
            request,
            f"Solo hay {product.stock} unidades disponibles "
            f"de este producto."
        )

    cart[str(product.id)] = new_quantity

    request.session[CART_SESSION_KEY] = cart
    request.session.modified = True

    messages.success(
        request,
        f"{product.name} se agregó al carrito."
    )

    return redirect("orders:cart")


@customer_required
def update_cart(request):

    if request.method != "POST":
        return redirect("orders:cart")

    product_id = request.POST.get("product_id")

    try:
        product_id = str(int(product_id))
        quantity = int(request.POST.get("quantity", 1))

    except (TypeError, ValueError):

        messages.error(
            request,
            "La cantidad indicada no es válida."
        )

        return redirect("orders:cart")

    cart = request.session.get(CART_SESSION_KEY, {})

    if not isinstance(cart, dict):
        cart = {}

    if quantity <= 0:

        cart.pop(product_id, None)

        messages.success(
            request,
            "Producto retirado del carrito."
        )

    else:

        product = Product.objects.filter(
            pk=product_id,
            is_published=True,
            category__is_active=True,
        ).first()

        if not product:

            cart.pop(product_id, None)

            messages.error(
                request,
                "Este producto ya no está disponible."
            )

        elif product.stock <= 0:

            cart.pop(product_id, None)

            messages.error(
                request,
                "El producto está agotado."
            )

        else:

            if quantity > product.stock:

                quantity = product.stock

                messages.warning(
                    request,
                    f"Solo hay {product.stock} unidades disponibles."
                )

            else:

                messages.success(
                    request,
                    "Cantidad actualizada."
                )

            cart[product_id] = quantity

    request.session[CART_SESSION_KEY] = cart
    request.session.modified = True

    return redirect("orders:cart")


@customer_required
def remove_from_cart(request, product_id):

    if request.method == "POST":

        cart = request.session.get(CART_SESSION_KEY, {})

        if not isinstance(cart, dict):
            cart = {}

        cart.pop(str(product_id), None)

        request.session[CART_SESSION_KEY] = cart
        request.session.modified = True

        messages.success(
            request,
            "Producto eliminado del carrito."
        )

    return redirect("orders:cart")


# =====================================================
# FINALIZAR COMPRA
# =====================================================

@customer_required
def checkout_view(request):

    cart_items, subtotal = get_cart_items(request)

    if not cart_items:

        messages.info(
            request,
            "Tu carrito está vacío."
        )

        return redirect("orders:cart")

    can_checkout = all(
        item["available"]
        for item in cart_items
    )

    if not can_checkout:

        messages.error(
            request,
            "Revisa las cantidades de los productos: "
            "algunos no tienen inventario suficiente."
        )

        return redirect("orders:cart")

    if request.method == "POST":

        shipping_name = request.POST.get(
            "shipping_name", ""
        ).strip()

        shipping_phone = request.POST.get(
            "shipping_phone", ""
        ).strip()

        shipping_address = request.POST.get(
            "shipping_address", ""
        ).strip()

        if not shipping_name or not shipping_phone or not shipping_address:

            messages.error(
                request,
                "Completa todos los datos de entrega."
            )

            return render(
                request,
                "orders/checkout.html",
                {
                    "cart_items": cart_items,
                    "subtotal": subtotal,
                    "shipping_name": shipping_name,
                    "shipping_phone": shipping_phone,
                    "shipping_address": shipping_address,
                },
            )

        session_cart = request.session.get(
            CART_SESSION_KEY, {}
        )

        try:

            with transaction.atomic():

                product_ids = sorted(
                    int(product_id)
                    for product_id in session_cart
                )

                locked_products = (
                    Product.objects
                    .select_for_update()
                    .select_related("category")
                    .filter(pk__in=product_ids)
                )

                products_by_id = {
                    str(product.id): product
                    for product in locked_products
                }

                order_lines = []
                current_subtotal = Decimal("0.00")

                for product_id, quantity in session_cart.items():

                    product = products_by_id.get(
                        str(product_id)
                    )

                    if (
                        not product
                        or not product.is_published
                        or not product.category.is_active
                    ):

                        raise ValueError(
                            "Uno de los productos ya no está disponible."
                        )

                    quantity = int(quantity)

                    if quantity <= 0 or product.stock < quantity:

                        raise ValueError(
                            f"No hay inventario suficiente "
                            f"de {product.name}."
                        )

                    unit_price = (
                        product.discount_price
                        if product.discount_price is not None
                        else product.price
                    )

                    line_total = unit_price * quantity

                    current_subtotal += line_total

                    order_lines.append({
                        "product": product,
                        "quantity": quantity,
                        "unit_price": unit_price,
                        "line_total": line_total,
                    })

                shipping_cost = Decimal("0.00")

                total = current_subtotal + shipping_cost

                order = Order.objects.create(
                    customer=request.user,
                    status=Order.Status.CONFIRMED,
                    payment_status=Order.PaymentStatus.APPROVED,
                    shipping_name=shipping_name,
                    shipping_phone=shipping_phone,
                    shipping_address=shipping_address,
                    subtotal=current_subtotal,
                    shipping_cost=shipping_cost,
                    total=total,
                )

                for line in order_lines:

                    product = line["product"]

                    OrderItem.objects.create(
                        order=order,
                        product=product,
                        product_name=product.name,
                        product_sku=product.sku,
                        unit_price=line["unit_price"],
                        quantity=line["quantity"],
                        line_total=line["line_total"],
                    )

                    product.stock -= line["quantity"]

                    product.save(
                        update_fields=["stock"]
                    )

        except ValueError as error:

            messages.error(request, str(error))

            return redirect("orders:cart")

        request.session[CART_SESSION_KEY] = {}
        request.session.modified = True

        messages.success(
            request,
            f"¡Compra realizada! Tu pedido es {order.order_number}."
        )

        return redirect(
            "orders:order_detail",
            pk=order.pk,
        )

    return render(
        request,
        "orders/checkout.html",
        {
            "cart_items": cart_items,
            "subtotal": subtotal,
            "shipping_name": (
                request.user.get_full_name()
                or request.user.username
            ),
        },
    )


# =====================================================
# HISTORIAL Y DETALLE DE PEDIDOS DEL CLIENTE
# =====================================================

@customer_required
def order_history(request):

    orders = Order.objects.filter(
        customer=request.user
    )

    return render(
        request,
        "orders/order_history.html",
        {
            "orders": orders,
        },
    )


@customer_required
def order_detail(request, pk):

    order = get_object_or_404(
        Order.objects.prefetch_related("items"),
        pk=pk,
        customer=request.user,
    )

    return render(
        request,
        "orders/order_detail.html",
        {
            "order": order,
        },
    )


# =====================================================
# CONTROL DE ACCESO PARA EMPLEADOS
# =====================================================

def employee_required(view_func):

    @login_required(login_url="accounts:employee_login")
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):

        if not request.user.is_employee:

            messages.error(
                request,
                "No tienes permiso para acceder a esta sección."
            )

            return redirect(
                "accounts:customer_dashboard"
            )

        return view_func(request, *args, **kwargs)

    return wrapper


def can_manage_order_status(user):
    """Solo gerentes y administradores pueden modificar estados."""

    return (
        user.is_superuser
        or user.employee_role in [
            "manager",
            "administrator",
        ]
    )


# =====================================================
# GESTIÓN ADMINISTRATIVA DE PEDIDOS
# =====================================================

@employee_required
def employee_order_list(request):
    """Muestra los pedidos realizados por los clientes."""

    orders = (
        Order.objects
        .select_related("customer")
        .order_by("-created_at")
    )

    search_query = request.GET.get("q", "").strip()

    selected_status = request.GET.get(
        "estado", ""
    ).strip()

    if search_query:

        orders = orders.filter(
            Q(order_number__icontains=search_query)
            | Q(customer__username__icontains=search_query)
            | Q(customer__first_name__icontains=search_query)
            | Q(customer__last_name__icontains=search_query)
            | Q(shipping_name__icontains=search_query)
        )

    valid_statuses = dict(Order.Status.choices)

    if selected_status in valid_statuses:

        orders = orders.filter(
            status=selected_status
        )

    else:
        selected_status = ""

    context = {
        "orders": orders,
        "search_query": search_query,
        "selected_status": selected_status,
        "status_choices": Order.Status.choices,
        "total_orders": orders.count(),
    }

    return render(
        request,
        "orders/management/order_list.html",
        context,
    )


@employee_required
def employee_order_detail(request, pk):
    """Muestra el detalle del pedido para los empleados."""

    order = get_object_or_404(
        Order.objects
        .select_related("customer")
        .prefetch_related("items__product"),
        pk=pk,
    )

    status_transitions = {
        Order.Status.CONFIRMED: [
            Order.Status.PREPARING,
            Order.Status.CANCELLED,
        ],

        Order.Status.PREPARING: [
            Order.Status.SHIPPED,
            Order.Status.CANCELLED,
        ],

        Order.Status.SHIPPED: [
            Order.Status.DELIVERED,
        ],

        Order.Status.DELIVERED: [],

        Order.Status.CANCELLED: [],
    }

    status_labels = dict(Order.Status.choices)

    available_statuses = [
        (status, status_labels[status])
        for status in status_transitions.get(
            order.status, []
        )
    ]

    # Control de permisos para modificar el estado.
    has_permission = can_manage_order_status(
        request.user
    )

    can_change_status = (
        has_permission
        and bool(available_statuses)
    )

    context = {
        "order": order,
        "available_statuses": available_statuses,
        "can_change_status": can_change_status,
    }

    return render(
        request,
        "orders/management/order_detail.html",
        context,
    )


@employee_required
@require_POST
def employee_order_update_status(request, pk):
    """Actualiza el estado solo si el empleado tiene autorización."""

    # Segunda comprobación de permisos en el servidor.
    if not can_manage_order_status(request.user):

        messages.error(
            request,
            "Tu cargo no tiene autorización para modificar "
            "el estado de los pedidos."
        )

        return redirect(
            "orders:employee_order_detail",
            pk=pk,
        )

    new_status = request.POST.get(
        "status", ""
    ).strip()

    status_transitions = {
        Order.Status.CONFIRMED: [
            Order.Status.PREPARING,
            Order.Status.CANCELLED,
        ],

        Order.Status.PREPARING: [
            Order.Status.SHIPPED,
            Order.Status.CANCELLED,
        ],

        Order.Status.SHIPPED: [
            Order.Status.DELIVERED,
        ],

        Order.Status.DELIVERED: [],

        Order.Status.CANCELLED: [],
    }

    with transaction.atomic():

        order = get_object_or_404(
            Order.objects.select_for_update(),
            pk=pk,
        )

        allowed_statuses = status_transitions.get(
            order.status, []
        )

        if new_status not in allowed_statuses:

            messages.error(
                request,
                "No se puede realizar ese cambio de estado "
                "para este pedido."
            )

            return redirect(
                "orders:employee_order_detail",
                pk=order.pk,
            )

        previous_status = order.status

        # Si se cancela, devolver las unidades al inventario.
        if new_status == Order.Status.CANCELLED:

            items = (
                OrderItem.objects
                .select_related("product")
                .filter(order=order)
            )

            for item in items:

                if item.product_id and item.product:

                    product = item.product

                    product.stock += item.quantity

                    product.save(
                        update_fields=["stock"]
                    )

        order.status = new_status

        order.save(
            update_fields=["status", "updated_at"]
        )

    status_labels = dict(Order.Status.choices)

    messages.success(
        request,
        f"El pedido {order.order_number} cambió de "
        f"{status_labels[previous_status]} a "
        f"{status_labels[new_status]}."
    )

    return redirect(
        "orders:employee_order_detail",
        pk=order.pk,
    )
