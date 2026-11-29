
from django import forms

from .models import Category, Product


# ==========================================
# FORMULARIO DE PRODUCTOS
# ==========================================

class ProductForm(forms.ModelForm):

    specifications = forms.JSONField(
        required=False,
        widget=forms.Textarea(
            attrs={
                "rows": 8,
                "placeholder": '{"memoria": "16 GB", "tipo": "GDDR7"}',
            }
        ),
        label="Especificaciones técnicas",
    )

    class Meta:
        model = Product

        fields = [
            "sku",
            "name",
            "brand",
            "category",
            "short_description",
            "description",
            "price",
            "discount_price",
            "stock",
            "image",
            "specifications",
            "is_featured",
            "is_published",
            "is_coming_soon",
        ]

        labels = {
            "sku": "Código SKU",
            "name": "Nombre del producto",
            "brand": "Marca",
            "category": "Categoría",
            "short_description": "Descripción corta",
            "description": "Descripción completa",
            "price": "Precio",
            "discount_price": "Precio promocional",
            "stock": "Existencias",
            "image": "Fotografía principal",
            "is_featured": "Producto destacado",
            "is_published": "Visible en el catálogo",
            "is_coming_soon": "Próximamente",
        }

        widgets = {
            "sku": forms.TextInput(
                attrs={"placeholder": "GPU-NVIDIA-001"}
            ),
            "name": forms.TextInput(
                attrs={"placeholder": "Nombre del producto"}
            ),
            "brand": forms.TextInput(
                attrs={"placeholder": "Marca del fabricante"}
            ),
            "short_description": forms.TextInput(
                attrs={"placeholder": "Descripción breve"}
            ),
            "description": forms.Textarea(attrs={"rows": 5}),
            "price": forms.NumberInput(
                attrs={"min": "0", "step": "0.01"}
            ),
            "discount_price": forms.NumberInput(
                attrs={"min": "0", "step": "0.01"}
            ),
            "stock": forms.NumberInput(attrs={"min": "0"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["category"].queryset = (
            Category.objects
            .filter(is_active=True)
            .order_by("name")
        )

        self.fields["category"].empty_label = (
            "Selecciona una categoría"
        )

        self.fields["specifications"].initial = (
            self.instance.specifications
            if self.instance and self.instance.pk
            else {}
        )

    def clean_sku(self):
        return self.cleaned_data["sku"].strip().upper()

    def clean_name(self):
        return self.cleaned_data["name"].strip()

    def clean_brand(self):
        return self.cleaned_data["brand"].strip()

    def clean_specifications(self):
        return self.cleaned_data.get("specifications") or {}


# ==========================================
# FORMULARIO DE CATEGORÍAS
# ==========================================

class CategoryForm(forms.ModelForm):

    class Meta:
        model = Category

        fields = [
            "name",
            "parent",
            "description",
            "image",
            "is_active",
        ]

        labels = {
            "name": "Nombre de la categoría",
            "parent": "Categoría principal",
            "description": "Descripción",
            "image": "Imagen de categoría",
            "is_active": "Categoría activa",
        }

        widgets = {
            "name": forms.TextInput(
                attrs={"placeholder": "Ejemplo: AMD Ryzen"}
            ),
            "description": forms.Textarea(
                attrs={
                    "rows": 4,
                    "placeholder": "Describe esta categoría.",
                }
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["parent"].queryset = (
            Category.objects
            .filter(
                parent__isnull=True,
                is_active=True,
            )
            .exclude(pk=self.instance.pk)
            .order_by("name")
        )

        self.fields["parent"].required = False
        self.fields["parent"].empty_label = (
            "Sin categoría principal"
        )

    def clean_name(self):
        return self.cleaned_data["name"].strip()


# ==========================================
# FORMULARIO DE INVENTARIO
# ==========================================

class InventoryStockForm(forms.Form):

    stock = forms.IntegerField(
        min_value=0,
        label="Nueva cantidad de existencias",
        widget=forms.NumberInput(
            attrs={
                "min": 0,
                "step": 1,
                "placeholder": "Introduce la nueva cantidad",
            }
        ),
        error_messages={
            "min_value": "Las existencias no pueden ser negativas.",
            "invalid": "Introduce una cantidad entera válida.",
            "required": "Debes indicar la cantidad de existencias.",
        },
    )
