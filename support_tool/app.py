"""Simple internal Flask app for Daily Brew support ("Where is my order?")."""

from datetime import date
import os
from flask import Flask, render_template, request

from db import (
    DEFAULT_DB_PATH,
    DEFAULT_ORDERS_CSV,
    DEFAULT_TICKETS_CSV,
    get_open_tickets_with_context,
    init_db,
    is_order_delayed,
    search_customer_orders,
)

app = Flask(__name__)


def get_today() -> date:
    """Read SUPPORT_TODAY (YYYY-MM-DD) from env, defaulting to fixed 2026-12-14."""
    raw = os.getenv("SUPPORT_TODAY", "2026-12-14").strip()
    return date.fromisoformat(raw)


def ensure_db_ready() -> None:
    """Load CSVs into SQLite if orders.db is missing or older than either CSV."""
    if not DEFAULT_DB_PATH.exists():
        init_db()
        return
    db_mtime = DEFAULT_DB_PATH.stat().st_mtime
    csv_mtimes = [
        p.stat().st_mtime
        for p in (DEFAULT_ORDERS_CSV, DEFAULT_TICKETS_CSV)
        if p.exists()
    ]
    if csv_mtimes and max(csv_mtimes) > db_mtime:
        init_db()


def suggest_reply(order: dict | None) -> str:
    """Build an editable suggested support reply based on the customer's latest order status."""
    if not order:
        return "Hi, thanks for reaching out to Daily Brew! Please share your order ID so we can check your order status right away."

    name = order["customer_name"]
    oid = order["order_id"]
    items = order["items"]
    status = order["status"]
    courier = order["courier"] or "our courier partner"
    awb = order["awb"] or "pending"

    if status == "packed":
        return (
            f"Hi {name}, your order {oid} ({items}) is packed and awaiting courier pickup. "
            "We will share your tracking number as soon as it ships."
        )
    if status == "shipped":
        if order.get("is_delayed"):
            return (
                f"Hi {name}, we see your order {oid} ({items}) was shipped via {courier} (AWB: {awb}) "
                f"over 7 days ago and hasn't been delivered yet. We are escalating this with {courier} "
                "and will update you shortly."
            )
        return (
            f"Hi {name}, your order {oid} ({items}) has shipped via {courier} (AWB: {awb}). "
            "Delivery typically takes 3–7 business days depending on your pin code."
        )
    if status == "delivered":
        return (
            f"Hi {name}, your order {oid} ({items}) via {courier} (AWB: {awb}) is marked as delivered. "
            "If you haven't received it, please check with reception/neighbours and reply here so we can help."
        )
    if status == "returned":
        return (
            f"Hi {name}, your order {oid} ({items}) via {courier} (AWB: {awb}) was returned to us. "
            "Would you like us to arrange a free reshipment or process a full refund?"
        )
    return f"Hi {name}, we are checking your order {oid} ({items}) and will update you shortly."


@app.route("/", methods=["GET"])
def index():
    ensure_db_ready()
    today = get_today()
    query = request.args.get("q", "").strip()
    matched_phone, search_orders = search_customer_orders(query)
    for o in search_orders:
        o["is_delayed"] = is_order_delayed(o, today=today)

    ctx = get_open_tickets_with_context(today=today)
    for t in ctx["open_tickets"]:
        t["suggested_reply"] = suggest_reply(t["latest_order"])

    return render_template(
        "index.html",
        query=query,
        matched_phone=matched_phone,
        search_orders=search_orders,
        open_tickets=ctx["open_tickets"],
        delayed_orders=ctx["delayed_orders"],
        multi_open_phones=ctx["multi_open_phones"],
    )


if __name__ == "__main__":
    ensure_db_ready()
    app.run(debug=False, port=5000)
