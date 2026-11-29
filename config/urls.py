
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static


urlpatterns = [
    path("admin/", admin.site.urls),

    # Autenticación
    path("", include("apps.accounts.urls")),

    # Catálogo de productos
    path("", include("apps.catalog.urls")),

    # Página pública
    path("", include("apps.core.urls")),

    # Carrito de compras y pedidos
    path("compras/", include("apps.orders.urls")),
    

]


# Servir fotografías durante el desarrollo local.
if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT,
    )
