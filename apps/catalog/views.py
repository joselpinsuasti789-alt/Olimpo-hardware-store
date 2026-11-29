
from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q, Prefetch, Count
from django.shortcuts import render, redirect, get_object_or_404

from .forms import ProductForm, CategoryForm
from .models import Category, Product


# =====================================================
# CONTROL DE ACCESO ADMINISTRATIVO
# =====================================================

def manager_or_admin_required(view_func):
    """
    Permite gestionar productos y categorías únicamente
    a gerentes, administradores y superusuarios.
    """

    @login_required(login_url="accounts:employee_login")
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):

        if not request.user.is_employee:
            messages.error(
                request,
                "No tienes permisos para acceder a esta sección."
            )
            return redirect("accounts:customer_dashboard")

        allowed_roles = ["manager", "administrator"]

        if (
            not request.user.is_superuser
            and request.user.employee_role not in allowed_roles
        ):
            messages.error(
                request,
                "Tu cargo no tiene autorización para gestionar el catálogo."
            )
            return redirect("accounts:employee_dashboard")

        return view_func(request, *args, **kwargs)

    return wrapper


# =====================================================
# CATÁLOGO PARA CLIENTES
# =====================================================

@login_required(login_url="accounts:customer_login")
def product_list(request):
    """Muestra el catálogo y permite filtrar por categorías."""

    if not request.user.is_customer:
        return redirect("accounts:employee_dashboard")

    products = (
        Product.objects
        .filter(
            is_published=True,
            category__is_active=True,
        )
        .select_related("category", "category__parent")
        .prefetch_related("gallery")
    )

    categories = (
        Category.objects
        .filter(is_active=True, parent__isnull=True)
        .prefetch_related(
            Prefetch(
                "subcategories",
                queryset=Category.objects.filter(is_active=True),
            )
        )
    )

    search_query = request.GET.get("q", "").strip()

    if search_query:
        products = products.filter(
            Q(name__icontains=search_query)
            | Q(brand__icontains=search_query)
            | Q(short_description__icontains=search_query)
            | Q(description__icontains=search_query)
            | Q(sku__icontains=search_query)
        )

    category_slug = request.GET.get("categoria", "").strip()
    selected_category = None
    selected_root_id = None

    if category_slug:
        selected_category = get_object_or_404(
            Category.objects.filter(is_active=True),
            slug=category_slug,
        )

        if selected_category.parent_id:
            products = products.filter(category=selected_category)
            selected_root_id = selected_category.parent_id

        else:
            child_ids = selected_category.subcategories.filter(
                is_active=True
            ).values_list("id", flat=True)

            products = products.filter(
                Q(category=selected_category)
                | Q(category_id__in=child_ids)
            )

            selected_root_id = selected_category.id

    context = {
        "products": products,
        "categories": categories,
        "search_query": search_query,
        "selected_category": selected_category,
        "selected_category_slug": category_slug,
        "selected_root_id": selected_root_id,
    }

    return render(request, "catalog/product_list.html", context)


@login_required(login_url="accounts:customer_login")
def product_detail(request, slug):
    """Muestra la información individual de un producto."""

    if not request.user.is_customer:
        return redirect("accounts:employee_dashboard")

    product = get_object_or_404(
        Product.objects
        .select_related("category", "category__parent")
        .prefetch_related("gallery"),
        slug=slug,
        is_published=True,
        category__is_active=True,
    )

    return render(
        request,
        "catalog/product_detail.html",
        {"product": product},
    )


# =====================================================
# GESTIÓN ADMINISTRATIVA DE PRODUCTOS
# =====================================================

@manager_or_admin_required
def employee_product_list(request):
    """Consulta los productos registrados en OLIMPO."""

    products = (
        Product.objects
        .select_related("category")
        .order_by("-created_at")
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
    }

    return render(
        request,
        "catalog/management/product_list.html",
        context,
    )


@manager_or_admin_required
def employee_product_create(request):
    """Registra un producto nuevo."""

    if request.method == "POST":
        form = ProductForm(request.POST, request.FILES)

        if form.is_valid():
            product = form.save()

            messages.success(
                request,
                f"El producto '{product.name}' fue registrado correctamente."
            )

            return redirect("catalog:employee_product_list")

        messages.error(
            request,
            "No se pudo registrar el producto. Revisa los campos indicados."
        )

    else:
        form = ProductForm()

    return render(
        request,
        "catalog/management/product_form.html",
        {
            "form": form,
            "page_title": "Registrar producto",
            "button_text": "GUARDAR PRODUCTO",
        },
    )


@manager_or_admin_required
def employee_product_update(request, pk):
    """Modifica un producto existente."""

    product = get_object_or_404(Product, pk=pk)

    if request.method == "POST":
        form = ProductForm(
            request.POST,
            request.FILES,
            instance=product,
        )

        if form.is_valid():
            updated_product = form.save()

            messages.success(
                request,
                f"El producto '{updated_product.name}' fue actualizado correctamente."
            )

            return redirect("catalog:employee_product_list")

        messages.error(
            request,
            "No se pudo actualizar el producto. Revisa los campos indicados."
        )

    else:
        form = ProductForm(instance=product)

    return render(
        request,
        "catalog/management/product_form.html",
        {
            "form": form,
            "page_title": "Modificar producto",
            "button_text": "GUARDAR CAMBIOS",
            "product": product,
        },
    )


@manager_or_admin_required
def employee_product_delete(request, pk):
    """Solicita confirmación y elimina un producto."""

    product = get_object_or_404(Product, pk=pk)

    if request.method == "POST":
        product_name = product.name
        product.delete()

        messages.success(
            request,
            f"El producto '{product_name}' fue eliminado correctamente."
        )

        return redirect("catalog:employee_product_list")

    return render(
        request,
        "catalog/management/product_confirm_delete.html",
        {"product": product},
    )


# =====================================================
# GESTIÓN ADMINISTRATIVA DE CATEGORÍAS
# =====================================================

@manager_or_admin_required
def employee_category_list(request):
    """Consulta las categorías y subcategorías registradas."""

    categories = (
        Category.objects
        .select_related("parent")
        .annotate(
            product_count=Count("products", distinct=True),
            subcategory_count=Count("subcategories", distinct=True),
        )
        .order_by("parent__name", "name")
    )

    context = {
        "categories": categories,
        "total_categories": categories.count(),
    }

    return render(
        request,
        "catalog/management/category_list.html",
        context,
    )


@manager_or_admin_required
def employee_category_create(request):
    """Registra una categoría principal o subcategoría."""

    if request.method == "POST":
        form = CategoryForm(request.POST, request.FILES)

        if form.is_valid():
            category = form.save()

            messages.success(
                request,
                f"La categoría '{category.name}' fue creada correctamente."
            )

            return redirect("catalog:employee_category_list")

        messages.error(
            request,
            "No se pudo crear la categoría. Revisa los campos indicados."
        )

    else:
        form = CategoryForm()

    return render(
        request,
        "catalog/management/category_form.html",
        {
            "form": form,
            "page_title": "Registrar categoría",
            "button_text": "GUARDAR CATEGORÍA",
        },
    )


@manager_or_admin_required
def employee_category_update(request, pk):
    """Modifica una categoría o subcategoría existente."""

    category = get_object_or_404(Category, pk=pk)

    if request.method == "POST":
        form = CategoryForm(
            request.POST,
            request.FILES,
            instance=category,
        )

        if form.is_valid():
            updated_category = form.save()

            messages.success(
                request,
                f"La categoría '{updated_category.name}' fue actualizada correctamente."
            )

            return redirect("catalog:employee_category_list")

        messages.error(
            request,
            "No se pudo actualizar la categoría. Revisa los campos indicados."
        )

    else:
        form = CategoryForm(instance=category)

    return render(
        request,
        "catalog/management/category_form.html",
        {
            "form": form,
            "page_title": "Modificar categoría",
            "button_text": "GUARDAR CAMBIOS",
            "category": category,
        },
    )


@manager_or_admin_required
def employee_category_delete(request, pk):
    """Elimina una categoría solamente si no tiene dependencias."""

    category = get_object_or_404(Category, pk=pk)

    product_count = category.products.count()
    subcategory_count = category.subcategories.count()

    if request.method == "POST":

        # Volver a comprobar las relaciones antes de eliminar.
        product_count = category.products.count()
        subcategory_count = category.subcategories.count()

        if product_count or subcategory_count:
            messages.error(
                request,
                "No puedes eliminar esta categoría porque tiene productos "
                "o subcategorías asociados. Reasigna esos registros primero."
            )

            return redirect("catalog:employee_category_list")

        category_name = category.name
        category.delete()

        messages.success(
            request,
            f"La categoría '{category_name}' fue eliminada correctamente."
        )

        return redirect("catalog:employee_category_list")

    return render(
        request,
        "catalog/management/category_confirm_delete.html",
        {
            "category": category,
            "product_count": product_count,
            "subcategory_count": subcategory_count,
        },
    )
