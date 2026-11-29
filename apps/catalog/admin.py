
from django.contrib import admin
from django.utils.html import format_html

from .models import Category, Product, ProductImage


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):

    list_display = (
        "name",
        "parent",
        "slug",
        "is_active",
        "created_at",
    )

    list_filter = (
        "is_active",
        "parent",
    )

    search_fields = (
        "name",
        "description",
        "parent__name",
    )

    prepopulated_fields = {
        "slug": ("name",),
    }

    fieldsets = (
        ("Información de categoría", {
            "fields": (
                "name",
                "slug",
                "parent",
                "description",
                "image",
                "is_active",
            )
        }),
    )


class ProductImageInline(admin.TabularInline):

    model = ProductImage
    extra = 1


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):

    list_display = (
        "image_preview",
        "sku",
        "name",
        "brand",
        "category",
        "price",
        "discount_price",
        "stock",
        "is_published",
        "is_featured",
    )

    list_filter = (
        "category",
        "brand",
        "is_published",
        "is_coming_soon",
        "is_featured",
    )

    search_fields = (
        "sku",
        "name",
        "brand",
        "description",
    )

    prepopulated_fields = {
        "slug": ("name",),
    }

    readonly_fields = (
        "created_at",
        "updated_at",
        "image_preview",
    )

    inlines = [ProductImageInline]

    fieldsets = (
        ("Identificación", {
            "fields": (
                "sku",
                "name",
                "slug",
                "brand",
                "category",
            )
        }),

        ("Información comercial", {
            "fields": (
                "short_description",
                "description",
                "price",
                "discount_price",
            )
        }),

        ("Inventario y fotografía", {
            "fields": (
                "stock",
                "image",
                "image_preview",
                "specifications",
            )
        }),

        ("Publicación", {
            "fields": (
                "is_published",
                "is_featured",
                "is_coming_soon",
            )
        }),

        ("Fechas", {
            "fields": (
                "created_at",
                "updated_at",
            )
        }),
    )

    @admin.display(description="Fotografía")
    def image_preview(self, obj):

        if obj and obj.image:
            return format_html(
                '<img src="{}" width="65" height="65" '
                'style="object-fit:contain;background:#eee;border-radius:6px;" />',
                obj.image.url,
            )

        return "Sin fotografía"


@admin.register(ProductImage)
class ProductImageAdmin(admin.ModelAdmin):

    list_display = (
        "product",
        "alt_text",
        "position",
    )

    list_filter = ("product__category",)

    search_fields = (
        "product__name",
        "alt_text",
    )
