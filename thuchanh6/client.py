import re
import secrets
from threading import Lock

import requests
from flask import Flask, flash, redirect, render_template, request, session

app = Flask(__name__)
app.secret_key = secrets.token_bytes(32)
app.config["SESSION_COOKIE_SAMESITE"] = "Strict"
sales_lock = Lock()


class ServiceError(Exception):
    pass


def api(port, path, method="GET", **body):
    headers = {}
    if "token" in session:
        headers["Authorization"] = "Bearer " + session["token"]
    try:
        response = requests.request(method, f"http://127.0.0.1:{port}{path}",
                                    json=body or None, headers=headers, timeout=30)
        data = response.json()
    except (requests.RequestException, ValueError):
        raise ServiceError(f"Không nhận được phản hồi hợp lệ từ dịch vụ {port}.")
    if response.status_code == 401:
        session.clear()
    if not response.ok:
        raise ServiceError(data.get("message", f"Lỗi dịch vụ {port}"))
    return data


@app.errorhandler(ServiceError)
def failure(error):
    if "token" not in session or request.method == "POST":
        flash(str(error))
        return redirect("/")
    return render_template("shop.html", error=str(error)), 502


@app.template_filter("money")
def money(value):
    return f"{value:,.2f}".rstrip("0").rstrip(".").translate(str.maketrans(",.", ".,")) + " ₫"


@app.post("/login")
def login():
    result = api(5000, "/", "POST", userName=request.form.get("username"),
                 password=request.form.get("password"))
    session["token"] = result["token"]
    return redirect("/")


@app.post("/logout")
def logout():
    session.clear()
    return redirect("/")


@app.get("/")
def shop():
    if "token" not in session:
        return render_template("shop.html")
    return render_template("shop.html", products=api(5001, "/products"),
                           orders=api(5002, "/orders"))


@app.post("/checkout")
def checkout():
    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip()
    if not name or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        raise ServiceError("Vui lòng nhập tên và email hợp lệ.")
    with sales_lock:
        products = {p["id"]: p for p in api(5001, "/products")}
        items = []
        for pid, product in products.items():
            raw = request.form.get(f"qty_{pid}", "0")
            if not re.fullmatch("[0-9]{1,10}", raw) or int(raw) > product["quantity"]:
                raise ServiceError(f"Số lượng không hợp lệ cho {product['name']}.")
            if int(raw):
                items.append(dict(product_id=pid, quantity=int(raw), unit_price=product["price"]))
        if not items:
            raise ServiceError("Hãy chọn ít nhất một sản phẩm.")
        oid = place_order(name, email, products, items)
    flash(f"Đã tạo đơn #{oid} và cập nhật tồn kho.")
    return redirect("/#orders")


def place_order(name, email, products, items):
    # Bài 4 yêu cầu ít nhất một dòng hàng khi tạo đơn.
    oid = api(5002, "/orders", "POST", customer_name=name, customer_email=email,
              items=items[:1])["order_id"]
    changed = {}
    try:
        for item in items[1:]:
            api(5002, "/order_items", "POST", order_id=oid, **item)
        for item in items:
            pid = item["product_id"]
            stock = products[pid]["quantity"]
            api(5001, f"/products/{pid}", "PUT", quantity=stock - item["quantity"])
            changed[pid] = stock
    except ServiceError as error:
        # Hoàn lại các lần trừ kho đã nhận phản hồi thành công.
        for pid, stock in changed.items():
            try:
                api(5001, f"/products/{pid}", "PUT", quantity=stock)
            except ServiceError:
                flash(f"Cần kiểm tra lại kho sản phẩm #{pid}.")
        try:
            api(5002, f"/orders/{oid}", "DELETE")
        except ServiceError:
            flash(f"Cần kiểm tra lại đơn #{oid}.")
        raise error
    return oid


@app.post("/complete/<int:oid>")
def complete(oid):
    with sales_lock:
        order = api(5002, f"/orders/{oid}")
        if order["status"] == "pending":
            api(5002, f"/orders/{oid}", "PUT", status="completed")
        elif order["status"] != "completed":
            raise ServiceError("Đơn đã hủy.")
        try:
            api(5003, "/reports/orders", "POST", order_id=oid)
            for pid in {item["product_id"] for item in order["items"]}:
                api(5003, "/reports/products", "POST", product_id=pid)
        except ServiceError:
            flash(f"Đơn #{oid} đã hoàn tất. Hãy tạo lại báo cáo.")
            raise
    flash(f"Đã cập nhật báo cáo cho đơn #{oid}.")
    return redirect(f"/reports?order={oid}")


@app.get("/reports")
def reports():
    orders = api(5003, "/reports/orders")
    oid = request.args.get("order", type=int)
    pid = request.args.get("product", type=int)
    detail = api(5003, f"/reports/orders/{oid}") if oid else None
    rows = api(5003, f"/reports/products/{pid}" if pid else "/reports/products")
    # Bài 5 trả cả dòng chi tiết từng đơn và dòng tổng hợp cho mỗi sản phẩm.
    order_ids = {row["id"] for row in orders}
    totals = [row for row in rows if row["order_report_id"] not in order_ids]
    return render_template("shop.html", reports=orders, totals=totals, detail=detail,
                           pid=pid, lines=[r for r in rows if r["order_report_id"] in order_ids],
                           order_numbers={r["id"]: r["order_id"] for r in orders})
