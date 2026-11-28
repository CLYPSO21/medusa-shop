import json
import os
import uuid
from flask import Flask, render_template, request, jsonify, session, redirect, url_for

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "medusa-shop-secret-key-2026")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "medusa123")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE_DIR, "store_data.json")

DEFAULT_CATEGORIES = [
    "Elektronik",
    "Oyun & Ekipman",
    "Giyim",
    "Ayakkabı & Çanta",
    "Ev & Yaşam",
    "Mutfak",
    "Kozmetik & Kişisel Bakım",
    "Spor & Outdoor",
    "Saat & Aksesuar",
    "Oto & Hobi",
    "Genel"
]

DEFAULT_PRODUCTS = [
    {
        "id": 1,
        "title": "Kablosuz Oyuncu Kulaklığı RGB Surround",
        "category": "Oyun & Ekipman",
        "price": 1249.00,
        "old_price": 1699.00,
        "rating": 4.8,
        "reviews": 342,
        "badge": "Kargo Bedava",
        "fast_delivery": True,
        "image": "https://images.unsplash.com/photo-1505740420928-5e560c06d30e?w=600&auto=format&fit=crop&q=80",
        "description": "Düşük gecikmeli kablosuz bağlantı, yumuşak pedler ve net mikrofon kalitesi."
    },
    {
        "id": 2,
        "title": "Mekanik RGB Klavye Red Switch Türkçe",
        "category": "Oyun & Ekipman",
        "price": 1590.00,
        "old_price": 2100.00,
        "rating": 4.9,
        "reviews": 518,
        "badge": "Hızlı Teslimat",
        "fast_delivery": True,
        "image": "https://images.unsplash.com/photo-1511467687858-23d96c32e4ae?w=600&auto=format&fit=crop&q=80",
        "description": "Sessiz ve tepkisel Red Switch yapısı, çoklu ışık modları ve dayanıklı tuş kapakları."
    },
    {
        "id": 3,
        "title": "Oversize Hoodie Streetwear Pamuklu",
        "category": "Giyim",
        "price": 799.50,
        "old_price": 1050.00,
        "rating": 4.6,
        "reviews": 129,
        "badge": "Avantajlı Paket",
        "fast_delivery": False,
        "image": "https://images.unsplash.com/photo-1556821840-3a63f95609a7?w=600&auto=format&fit=crop&q=80",
        "description": "3 iplik şardonlu kumaş, modern kesim ve dört mevsim rahat kullanım."
    },
    {
        "id": 4,
        "title": "Akıllı Saat AMOLED Ekran Nabız & Spor",
        "category": "Elektronik",
        "price": 1899.00,
        "old_price": 2499.00,
        "rating": 4.7,
        "reviews": 276,
        "badge": "Kargo Bedava",
        "fast_delivery": True,
        "image": "https://images.unsplash.com/photo-1523275335684-37898b6baf30?w=600&auto=format&fit=crop&q=80",
        "description": "Canlı ekran, bildirim desteği, uzun pil ömrü ve değiştirilebilir kayış."
    }
]

MEMORY_STATE = {
    "products": [dict(p) for p in DEFAULT_PRODUCTS],
    "orders": [],
    "custom_categories": []
}


def load_store_data():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                raw = json.load(f)
            products = raw.get("products") if isinstance(raw.get("products"), list) else [dict(p) for p in DEFAULT_PRODUCTS]
            orders = raw.get("orders") if isinstance(raw.get("orders"), list) else []
            custom_cats = raw.get("custom_categories") if isinstance(raw.get("custom_categories"), list) else []
            MEMORY_STATE["products"] = products
            MEMORY_STATE["orders"] = orders
            MEMORY_STATE["custom_categories"] = custom_cats
            return products, orders, custom_cats
        except Exception:
            pass
    return MEMORY_STATE["products"], MEMORY_STATE["orders"], MEMORY_STATE["custom_categories"]


def save_store_data(products, orders, custom_categories):
    MEMORY_STATE["products"] = products
    MEMORY_STATE["orders"] = orders
    MEMORY_STATE["custom_categories"] = custom_categories
    try:
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump(
                {
                    "products": products,
                    "orders": orders,
                    "custom_categories": custom_categories
                },
                f,
                ensure_ascii=False,
                indent=2
            )
    except Exception:
        pass


def get_all_categories(products, custom_categories):
    merged = list(DEFAULT_CATEGORIES)
    for c in custom_categories:
        if c and c not in merged:
            merged.append(c)
    for p in products:
        cat = (p.get("category") or "").strip()
        if cat and cat not in merged:
            merged.append(cat)
    return ["Tümü"] + merged


def is_admin():
    return session.get("is_admin") is True


@app.route("/")
def index():
    products, _, custom_cats = load_store_data()
    categories = get_all_categories(products, custom_cats)
    return render_template("index.html", categories=categories)


@app.route("/api/products", methods=["GET"])
def get_products():
    products, _, custom_cats = load_store_data()
    q = (request.args.get("q") or "").strip().lower()
    category = (request.args.get("category") or "Tümü").strip()
    sort_by = (request.args.get("sort") or "popular").strip()

    filtered = []
    for p in products:
        p_cat = (p.get("category") or "").strip()
        if category != "Tümü" and p_cat.lower() != category.lower():
            continue
        haystack = f"{p.get('title', '')} {p_cat} {p.get('description', '')} {p.get('badge', '')}".lower()
        if q and q not in haystack:
            continue
        filtered.append(p)

    if sort_by == "price_asc":
        filtered.sort(key=lambda x: float(x.get("price", 0)))
    elif sort_by == "price_desc":
        filtered.sort(key=lambda x: float(x.get("price", 0)), reverse=True)
    elif sort_by == "rating":
        filtered.sort(key=lambda x: float(x.get("rating", 0)), reverse=True)
    else:
        filtered.sort(key=lambda x: int(x.get("reviews", 0)), reverse=True)

    categories = get_all_categories(products, custom_cats)
    return jsonify({"products": filtered, "categories": categories})


@app.route("/api/orders", methods=["POST"])
def create_order():
    products, orders, custom_cats = load_store_data()
    data = request.get_json(silent=True) or {}
    customer_name = (data.get("customer_name") or "").strip()
    phone = (data.get("phone") or "").strip()
    address = (data.get("address") or "").strip()
    items = data.get("items") or []

    if not customer_name or not phone or not address or not items:
        return jsonify({"ok": False, "error": "Lütfen ad soyad, telefon, adres ve sepet ürünlerini doldurun."}), 400

    total = 0.0
    clean_items = []
    for item in items:
        try:
            pid = int(item.get("id"))
            qty = int(item.get("qty", 1))
        except (TypeError, ValueError):
            continue
        if qty < 1:
            continue
        prod = next((p for p in products if int(p.get("id", -1)) == pid), None)
        if prod:
            price = float(prod.get("price", 0))
            line_total = round(price * qty, 2)
            total = round(total + line_total, 2)
            clean_items.append({
                "id": prod["id"],
                "title": prod["title"],
                "price": price,
                "qty": qty,
                "line_total": line_total
            })

    if not clean_items:
        return jsonify({"ok": False, "error": "Sepette geçerli ürün bulunamadı."}), 400

    order = {
        "order_code": f"MDS-{str(uuid.uuid4())[:6].upper()}",
        "customer_name": customer_name,
        "phone": phone,
        "address": address,
        "items": clean_items,
        "total": total,
        "status": "Sipariş Alındı"
    }
    orders.insert(0, order)
    save_store_data(products, orders, custom_cats)
    return jsonify({"ok": True, "order": order})


@app.route("/admin", methods=["GET", "POST"])
def admin():
    error = None
    if request.method == "POST":
        password = request.form.get("password") or ""
        if password == ADMIN_PASSWORD:
            session["is_admin"] = True
            return redirect(url_for("admin"))
        error = "Şifre hatalı kanka."

    if not is_admin():
        return render_template("index.html", categories=["Tümü"], admin_login=True, admin_error=error)

    products, orders, custom_cats = load_store_data()
    categories = get_all_categories(products, custom_cats)
    selectable_categories = [c for c in categories if c != "Tümü"]

    return render_template(
        "index.html",
        categories=categories,
        selectable_categories=selectable_categories,
        admin_panel=True,
        products_list=products,
        orders_list=orders
    )


@app.route("/admin/logout")
def admin_logout():
    session.pop("is_admin", None)
    return redirect(url_for("index"))


@app.route("/api/admin/products", methods=["POST"])
def admin_add_product():
    if not is_admin():
        return jsonify({"ok": False, "error": "Yetkisiz erişim."}), 401

    products, orders, custom_cats = load_store_data()
    data = request.get_json(silent=True) or {}

    title = (data.get("title") or "").strip()
    category = (data.get("category") or "Genel").strip() or "Genel"
    description = (data.get("description") or "Kaliteli ve özenle seçilmiş ürün.").strip()
    badge = (data.get("badge") or "Kargo Bedava").strip() or "Kargo Bedava"
    fast_delivery = bool(data.get("fast_delivery", True))
    image = (data.get("image") or "").strip()

    if not image.startswith(("http://", "https://")):
        image = "https://images.unsplash.com/photo-1523275335684-37898b6baf30?w=600&auto=format&fit=crop&q=80"

    try:
        price = round(float(data.get("price")), 2)
        old_price_raw = data.get("old_price")
        old_price = round(float(old_price_raw), 2) if old_price_raw not in (None, "") else None
        rating = round(float(data.get("rating") or 4.8), 1)
    except (TypeError, ValueError):
        return jsonify({"ok": False, "error": "Fiyat veya puan değeri geçersiz."}), 400

    if not title or price <= 0:
        return jsonify({"ok": False, "error": "Ürün adı ve geçerli bir fiyat zorunludur."}), 400

    if category not in DEFAULT_CATEGORIES and category not in custom_cats:
        custom_cats.append(category)

    next_id = max([int(p.get("id", 0)) for p in products], default=0) + 1
    new_prod = {
        "id": next_id,
        "title": title,
        "category": category,
        "price": price,
        "old_price": old_price,
        "rating": min(max(rating, 1.0), 5.0),
        "reviews": 1,
        "badge": badge,
        "fast_delivery": fast_delivery,
        "image": image,
        "description": description
    }
    products.insert(0, new_prod)
    save_store_data(products, orders, custom_cats)
    return jsonify({"ok": True, "product": new_prod})


@app.route("/api/admin/products/<int:product_id>", methods=["DELETE"])
def admin_delete_product(product_id):
    if not is_admin():
        return jsonify({"ok": False, "error": "Yetkisiz erişim."}), 401

    products, orders, custom_cats = load_store_data()
    before = len(products)
    products = [p for p in products if int(p.get("id", -1)) != product_id]
    if len(products) == before:
        return jsonify({"ok": False, "error": "Ürün bulunamadı."}), 404

    save_store_data(products, orders, custom_cats)
    return jsonify({"ok": True})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)
