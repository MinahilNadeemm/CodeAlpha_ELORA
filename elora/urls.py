from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path
from shop import views

urlpatterns = [
    path("", views.home),
    path("admin/", admin.site.urls),
    path("api/register/", views.register),
    path("api/login/", views.sign_in),
    path("api/logout/", views.sign_out),
    path("api/sync/", views.sync),
    path("api/orders/", views.place_order),
    path("api/orders/<int:pk>/cancel/", views.cancel_order),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
