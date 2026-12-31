from django.test import TestCase
from .models import Order, Product


class ShopFlow(TestCase):
    def post(self, path, **body):
        return self.client.post(f"/api/{path}", body, content_type="application/json")

    def test_register_order_cancel(self):
        ship = dict(name="A", phone="1", address="B", city="Lahore", payment="Cash on delivery")
        cart = [{"id": "golden-twist", "q": 2, "price": 1}]
        self.assertEqual(self.post("orders/", items=cart, **ship).status_code, 400)  # signed out
        r = self.post("register/", name="A", email="a@x.com", password="Str0ng-pass-91", cart=cart)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self.post("orders/", items=cart, **ship).status_code, 200)
        order = Order.objects.get()
        self.assertEqual(order.total, 1850 * 2 + 350)  # server price, not the browser's
        self.assertEqual(Product.objects.get(slug="golden-twist").stock, 48)
        self.assertContains(self.client.get("/"), order.number)
        self.assertEqual(self.post(f"orders/{order.pk}/cancel/").status_code, 200)
        self.assertEqual(self.post(f"orders/{order.pk}/cancel/").status_code, 400)
        self.assertEqual(Product.objects.get(slug="golden-twist").stock, 50)
