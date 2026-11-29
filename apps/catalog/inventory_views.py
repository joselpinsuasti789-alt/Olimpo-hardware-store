
from django.contrib import messages
from django.db import transaction
from django.db.models import Q
from django.shortcuts import render, redirect, get_object_or_404

from .forms import InventoryStockForm
from .models import Product
from .views import manager_or_admin_required


@manager_or_admin_required
def inventory_list(request):
    """Muestra el inventario general de OLIMPO."""

    products = (
        Product.objects
        .select_related("category")
        .order_by("stock", "name")
    )

    search_query = request.GET.get("q", "").strip()

    if search_query:
        products = products.filter(
            Q(name__icontains=search_query)
            | Q(brand__icontains=search_query)
            | Q(sku__icontains=search_query)
            | Q(category__name__icontains=search_query)
        )

    context = {
        "products": products,
        "search_query": search_query,
        "total_products": Product.objects.count(),
        "low_stock_count": Product.objects.filter(
            stock__gt=0,
            stock__lte=5,
        ).count(),
        "out_of_stock_count": Product.objects.filter(
            stock=0,
        ).count(),
    }

    return render(
        request,
        "catalog/management/inventory_list.html",
        context,
    )


@manager_or_admin_required
def inventory_stock_update(request, pk):
    """Actualiza las existencias de un producto."""

    product = get_object_or_404(Product, pk=pk)

    if request.method == "POST":

        form = InventoryStockForm(request.POST)

        if form.is_valid():

            new_stock = form.cleaned_data["stock"]

            with transaction.atomic():

                product = get_object_or_404(
                    Product.objects.select_for_update(),
                    pk=pk,
                )

                old_stock = product.stock
                product.stock = new_stock

                product.save(
                    update_fields=["stock", "updated_at"]
                )

            messages.success(
                request,
                f"Inventario actualizado para '{product.name}'. "
                f"Existencias anteriores: {old_stock}. "
                f"Nuevas existencias: {new_stock}."
            )

            return redirect("catalog:inventory_list")

        messages.error(
            request,
            "No se pudo actualizar el inventario. "
            "Revisa la cantidad indicada."
        )

    else:
        form = InventoryStockForm(
            initial={"stock": product.stock}
        )

    return render(
        request,
        "catalog/management/inventory_form.html",
        {
            "form": form,
            "product": product,
        },
    )
