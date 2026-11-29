
from django.db import models
from django.core.exceptions import ValidationError
from django.utils.text import slugify


def generate_unique_slug(instance, value):
    """Genera un slug único a partir de un nombre."""

    base_slug = slugify(value) or "producto"
    slug = base_slug
    counter = 2

    model = instance.__class__

    while model.objects.filter(slug=slug).exclude(pk=instance.pk).exists():
        slug = f"{base_slug}-{counter}"
        counter += 1

    return slug


class Category(models.Model):

    name = models.CharField(
        max_length=100,
        unique=True,
        verbose_name="Nombre",
    )

    slug = models.SlugField(
        max_length=120,
        unique=True,
        blank=True,
    )

    parent = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="subcategories",
        verbose_name="Categoría principal",
    )

    description = models.TextField(
        blank=True,
        verbose_name="Descripción",
    )

    image = models.ImageField(
        upload_to="categories/",
        blank=True,
        null=True,
        verbose_name="Imagen",
    )

    is_active = models.BooleanField(
        default=True,
        verbose_name="Categoría activa",
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Categoría"
        verbose_name_plural = "Categorías"
        ordering = ["name"]

    def clean(self):
        super().clean()

        if not self.parent_id:
            return

        if self.pk is not None and self.parent_id == self.pk:
            raise ValidationError(
                "Una categoría no puede ser su propia categoría principal."
            )

        if self.parent.parent_id is not None:
            raise ValidationError(
                "Solo permitimos categorías principales y subcategorías."
            )

        if self.pk is not None and self.subcategories.exists():
            raise ValidationError(
                "Una categoría con subcategorías no puede convertirse "
                "en una subcategoría."
            )

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = generate_unique_slug(self, self.name)

        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        if self.parent:
            return f"{self.parent.name} → {self.name}"

        return self.name


class Product(models.Model):

    sku = models.CharField(
        max_length=40,
        unique=True,
        verbose_name="Código SKU",
    )

    name = models.CharField(
        max_length=180,
        verbose_name="Nombre del producto",
    )

    slug = models.SlugField(
        max_length=200,
        unique=True,
        blank=True,
    )

    brand = models.CharField(
        max_length=100,
        verbose_name="Marca",
    )

    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name="products",
        verbose_name="Categoría",
    )

    short_description = models.CharField(
        max_length=250,
        blank=True,
        verbose_name="Descripción corta",
    )

    description = models.TextField(
        verbose_name="Descripción completa",
    )

    price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        verbose_name="Precio",
    )

    discount_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        blank=True,
        null=True,
        verbose_name="Precio promocional",
    )

    stock = models.PositiveIntegerField(
        default=0,
        verbose_name="Existencias",
    )

    image = models.ImageField(
        upload_to="products/",
        blank=True,
        null=True,
        verbose_name="Fotografía principal",
    )

    specifications = models.JSONField(
        default=dict,
        blank=True,
        verbose_name="Especificaciones técnicas",
    )

    is_featured = models.BooleanField(
        default=False,
        verbose_name="Producto destacado",
    )

    is_published = models.BooleanField(
        default=False,
        verbose_name="Visible en el catálogo",
    )

    is_coming_soon = models.BooleanField(
        default=False,
        verbose_name="Próximamente",
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Producto"
        verbose_name_plural = "Productos"
        ordering = ["-created_at"]

    def clean(self):
        super().clean()

        if (
            self.discount_price is not None
            and self.price is not None
            and self.discount_price >= self.price
        ):
            raise ValidationError({
                "discount_price": (
                    "El precio promocional debe ser inferior al precio normal."
                )
            })

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = generate_unique_slug(self, self.name)

        self.full_clean()
        super().save(*args, **kwargs)

    @property
    def current_price(self):
        return self.discount_price or self.price

    @property
    def stock_status(self):

        if self.is_coming_soon:
            return "Próximamente"

        if self.stock == 0:
            return "Agotado"

        if self.stock <= 5:
            return "Últimas unidades"

        return "Disponible"

    @property
    def is_available(self):
        return (
            self.is_published
            and not self.is_coming_soon
            and self.stock > 0
        )

    def __str__(self):
        return f"{self.name} ({self.sku})"


class ProductImage(models.Model):

    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="gallery",
        verbose_name="Producto",
    )

    image = models.ImageField(
        upload_to="products/gallery/",
        verbose_name="Fotografía",
    )

    alt_text = models.CharField(
        max_length=180,
        blank=True,
        verbose_name="Descripción de imagen",
    )

    position = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name = "Fotografía del producto"
        verbose_name_plural = "Galería de fotografías"
        ordering = ["position"]

    def __str__(self):
        return f"Fotografía de {self.product.name}"
