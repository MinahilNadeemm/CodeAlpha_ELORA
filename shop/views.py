import json
from functools import wraps

from django.conf import settings
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.core.validators import validate_email
from django.db import transaction
from django.db.models import F
from django.http import HttpResponse, JsonResponse
from django.middleware.csrf import get_token
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST

from .models import Order, OrderItem, Product, SavedState


class Bad(Exception):
    pass


def api(view):
    @wraps(view)
    @require_POST
    def wrapped(request, **kwargs):
        try:
            data = json.loads(request.body or "{}")
            if not isinstance(data, dict):
                raise ValueError
            return JsonResponse(view(request, data, **kwargs) or {"ok": True})
        except Bad as e:
            return JsonResponse({"error": str(e)}, status=400)
        except (ValueError, TypeError, KeyError):
            return JsonResponse({"error": "Invalid request."}, status=400)
    return wrapped


def need_user(request):
    if not request.user.is_authenticated:
        raise Bad("Please sign in first.")


def clean_cart(items):
    ids = set(Product.objects.filter(active=True).values_list("slug", flat=True))
    cart = {}
    for i in (items or [])[:100]:
        q = int(i["q"])
        if i["id"] in ids and q > 0:
            cart[i["id"]] = min(cart.get(i["id"], 0) + q, 99)
    return [{"id": k, "q": v} for k, v in cart.items()]


def clean_wishlist(ids):
    known = set(Product.objects.values_list("slug", flat=True))
    return list(dict.fromkeys(x for x in (ids or [])[:200] if x in known))


def merge_guest(user, data):
    """Add what was picked before signing in to the saved cart."""
    state, _ = SavedState.objects.get_or_create(user=user)
    saved = {i["id"]: i["q"] for i in state.cart}
    for i in clean_cart(data.get("cart")):
        saved[i["id"]] = max(saved.get(i["id"], 0), i["q"])
    state.cart = [{"id": k, "q": v} for k, v in saved.items()]
    state.wishlist = clean_wishlist(state.wishlist + clean_wishlist(data.get("wishlist")))
    state.save()


@api
def register(request, data):
    name, email = data["name"].strip()[:120], data["email"].strip().lower()
    if not name:
        raise Bad("Please enter your name.")
    try:
        validate_email(email)
        validate_password(data["password"])
    except ValidationError as e:
        raise Bad(" ".join(e.messages))
    if len(email) > 150 or User.objects.filter(username=email).exists():
        raise Bad("That email already has an account. Sign in instead.")
    user = User.objects.create_user(username=email, email=email, password=data["password"], first_name=name)
    login(request, user)
    merge_guest(user, data)


@api
def sign_in(request, data):
    email = data["email"].strip().lower()
    key = f"login:{request.META.get('REMOTE_ADDR')}:{email}".replace(" ", "")
    tries = cache.get(key, 0)
    if tries >= 10:
        raise Bad("Too many attempts. Try again in 10 minutes.")
    user = authenticate(request, username=email, password=data["password"])
    if not user:
        cache.set(key, tries + 1, 600)
        raise Bad("Email or password is incorrect.")
    cache.delete(key)
    login(request, user)
    merge_guest(user, data)


@api
def sign_out(request, data):
    logout(request)


@api
def sync(request, data):
    need_user(request)
    state, _ = SavedState.objects.get_or_create(user=request.user)
    if "cart" in data:
        state.cart = clean_cart(data["cart"])
    if "wishlist" in data:
        state.wishlist = clean_wishlist(data["wishlist"])
    state.save()


@api
def place_order(request, data):
    need_user(request)
    ship = {k: str(data.get(k, "")).strip() for k in ("name", "phone", "address", "city", "payment")}
    if not all(ship.values()):
        raise Bad("Please fill in every field.")
    if ship["payment"] not in ("Cash on delivery",):
        raise Bad("Unknown payment method.")
    for field, value in ship.items():
        if len(value) > Order._meta.get_field(field).max_length:
            raise Bad(f"The {field} is too long.")
    cart = clean_cart(data.get("items"))
    if not cart:
        raise Bad("Your bag is empty.")
    with transaction.atomic():
        order, subtotal = Order.objects.create(user=request.user, **ship), 0
        for line in cart:
            p = Product.objects.get(slug=line["id"])
            # One conditional update, so two buyers cannot take the same stock
            if not Product.objects.filter(pk=p.pk, stock__gte=line["q"]).update(stock=F("stock") - line["q"]):
                raise Bad(f"Not enough stock for {p.name}.")
            OrderItem.objects.create(order=order, product=p, quantity=line["q"], price=p.price)
            subtotal += p.price * line["q"]
        order.total = subtotal + (0 if subtotal > 10000 else 350)
        order.save()
        SavedState.objects.update_or_create(user=request.user, defaults={"cart": []})
    send_mail(f"ELORA order {order.number}", f"Thank you. Your total is Rs {order.total:,}.",
              settings.DEFAULT_FROM_EMAIL, [request.user.email], fail_silently=True)
    return {"id": order.number}


@api
def cancel_order(request, data, pk):
    need_user(request)
    with transaction.atomic():
        mine = Order.objects.filter(pk=pk, user=request.user)
        if not mine.filter(status="Placed").update(status="Cancelled"):
            raise Bad("This order can no longer be cancelled.")
        mine.get().restock()


@never_cache
def home(request):
    boot = {"csrf": get_token(request), "user": None, "orders": [], "cart": [], "wishlist": [], "products": [
        {"id": p.slug, "name": p.name, "cat": p.category, "price": p.price, "photo": p.slug, "style": p.style,
         "tone": p.tone, "flag": p.flag, "desc": p.description, "image": p.image.url if p.image else ""}
        for p in Product.objects.filter(active=True)]}
    if request.user.is_authenticated:
        u = request.user
        state, _ = SavedState.objects.get_or_create(user=u)
        boot.update(user={"name": u.first_name or u.username, "email": u.email},
                    cart=state.cart, wishlist=state.wishlist)
        for o in Order.objects.filter(user=u).prefetch_related("items__product"):
            boot["orders"].append({"pk": o.pk, "id": o.number, "date": o.created.strftime("%d %b %Y"),
                "status": o.status, "total": o.total, "ship": {"payment": o.payment, "city": o.city},
                "items": [{"name": i.product.name, "q": i.quantity} for i in o.items.all()]})
    safe = json.dumps(boot).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    page = (settings.BASE_DIR / "frontend" / "index.html").read_text(encoding="utf-8")
    return HttpResponse(page.replace("__BOOT__", safe, 1))
