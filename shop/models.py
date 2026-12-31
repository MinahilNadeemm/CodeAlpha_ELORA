from django.conf import settings
from django.db import models, transaction


class Product(models.Model):
    slug = models.SlugField(unique=True)
    name = models.CharField(max_length=120)
    category = models.CharField(max_length=20, choices=[(c, c) for c in ("Jewellery", "Handbags", "Sunglasses", "Watches")])
    price = models.PositiveIntegerField(help_text="PKR")
    style = models.CharField(max_length=20, choices=[(s, s) for s in ("minimal", "elegant", "bold", "contemporary")])
    tone = models.CharField(max_length=20, choices=[(t, t) for t in ("gold", "plum", "mauve", "black", "pearl")])
    flag = models.CharField(max_length=5, blank=True, choices=[("new", "new"), ("best", "best")])
    description = models.TextField(blank=True)
    image = models.FileField(upload_to="products/", blank=True, help_text="Only for new products or to replace a photo")
    stock = models.PositiveIntegerField(default=50)
    active = models.BooleanField(default=True)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return self.name


class SavedState(models.Model):
    """Cart and wishlist of a signed-in customer."""
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    cart = models.JSONField(default=list)
    wishlist = models.JSONField(default=list)


class Order(models.Model):
    STATUSES = [(s, s) for s in ("Placed", "Shipped", "Delivered", "Cancelled")]
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=10, choices=STATUSES, default="Placed")
    name = models.CharField(max_length=120)
    phone = models.CharField(max_length=30)
    address = models.CharField(max_length=250)
    city = models.CharField(max_length=80)
    payment = models.CharField(max_length=30)
    total = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["-id"]

    @property
    def number(self):
        return f"EL-{self.pk:05d}"

    def __str__(self):
        return self.number

    @transaction.atomic
    def restock(self):
        for item in self.items.all():
            Product.objects.filter(pk=item.product_id).update(stock=models.F("stock") + item.quantity)


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    quantity = models.PositiveIntegerField()
    price = models.PositiveIntegerField()
