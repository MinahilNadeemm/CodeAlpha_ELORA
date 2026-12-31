from django import forms
from django.contrib import admin
from .models import Order, OrderItem, Product


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "price", "stock", "active")
    list_editable = ("price", "stock", "active")
    list_filter = ("category", "active")
    search_fields = ("name", "slug")


class Items(admin.TabularInline):
    model, extra, can_delete = OrderItem, 0, False
    readonly_fields = fields = ("product", "quantity", "price")

    def has_add_permission(self, *args):
        return False


class OrderForm(forms.ModelForm):
    def clean_status(self):
        status = self.cleaned_data["status"]
        if self.initial.get("status") == "Cancelled" and status != "Cancelled":
            raise forms.ValidationError("A cancelled order cannot be reopened.")
        return status


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    form, inlines = OrderForm, [Items]
    list_display = ("number", "name", "city", "total", "status", "created")
    list_filter = ("status",)
    readonly_fields = ("user", "total", "created")

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if "status" in form.changed_data and obj.status == "Cancelled":
            obj.restock()
