"""Simple internal Flask app for Daily Brew support ("Where is my order?")."""

from datetime import date
import os
from flask import Flask, render_template_string, request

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


PAGE_TEMPLATE = """
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Daily Brew Support — Order Lookup</title>
  <style>
    body { font-family: system-ui, -apple-system, sans-serif; max-width: 1080px; margin: 24px auto; padding: 0 16px; color: #1f2937; background: #f9fafb; }
    h1, h2 { margin-bottom: 8px; }
    .card { background: #fff; border: 1px solid #e5e7eb; border-radius: 8px; padding: 16px; margin-bottom: 16px; }
    .flagged-row { background: #fef2f2; }
    .multi-ticket-card { border-left: 4px solid #d97706; background: #fffbeb; }
    .delayed-card { border-left: 4px solid #dc2626; }
    .badge { display: inline-block; padding: 2px 8px; border-radius: 999px; font-size: 12px; font-weight: 600; margin-right: 6px; }
    .badge-red { background: #fee2e2; color: #991b1b; }
    .badge-amber { background: #fef3c7; color: #92400e; }
    .badge-gray { background: #e5e7eb; color: #374151; }
    form.search { display: flex; gap: 8px; margin-bottom: 12px; }
    input[type="text"] { flex: 1; padding: 8px 10px; border: 1px solid #d1d5db; border-radius: 6px; font-size: 14px; }
    button { padding: 8px 14px; border: none; border-radius: 6px; background: #111827; color: #fff; cursor: pointer; font-size: 14px; }
    table { width: 100%; border-collapse: collapse; font-size: 14px; margin-top: 8px; }
    th, td { text-align: left; padding: 8px; border-bottom: 1px solid #e5e7eb; }
    textarea { width: 100%; box-sizing: border-box; min-height: 70px; margin-top: 8px; padding: 8px; border: 1px solid #d1d5db; border-radius: 6px; font-family: inherit; font-size: 14px; }
    .muted { color: #6b7280; font-size: 13px; }
  </style>
</head>
<body>
  <h1>Daily Brew Support — Where Is My Order?</h1>
  <p class="muted">
    Open tickets: <strong>{{ open_tickets|length }}</strong> |
    <span class="badge badge-red">Shipped &gt; 7d ago (not delivered): {{ delayed_orders|length }}</span>
    <span class="badge badge-amber">Customers with &gt; 1 open ticket: {{ multi_open_phones|length }}</span>
  </p>

  <div class="card">
    <h2>Search Customer Orders</h2>
    <form class="search" method="get" action="/">
      <input type="text" name="q" value="{{ query }}" placeholder="Phone (+91 / 10-digit), Order ID (DB10231), or AWB (DL883201)">
      <button type="submit">Search</button>
    </form>
    {% if query %}
      {% if search_orders %}
        <p>
          Customer phone: <strong>{{ matched_phone }}</strong>
          {% if matched_phone in multi_open_phones %}
            <span class="badge badge-amber">MORE THAN 1 OPEN TICKET</span>
          {% endif %}
          ({{ search_orders|length }} order(s), newest first)
        </p>
        <table>
          <thead>
            <tr><th>Order ID</th><th>Created</th><th>Status</th><th>Courier / AWB</th><th>Items</th><th>Total</th><th>Flags</th></tr>
          </thead>
          <tbody>
            {% for o in search_orders %}
            <tr class="{% if o.is_delayed %}flagged-row{% endif %}">
              <td><strong>{{ o.order_id }}</strong></td>
              <td>{{ o.created_at }}</td>
              <td>{{ o.status }}</td>
              <td>{{ o.courier or "—" }} / {{ o.awb or "—" }}</td>
              <td>{{ o['items'] }}</td>
              <td>₹{{ o.total }}</td>
              <td>{% if o.is_delayed %}<span class="badge badge-red">SHIPPED &gt; 7D AGO</span>{% endif %}</td>
            </tr>
            {% endfor %}
          </tbody>
        </table>
      {% else %}
        <p class="muted">No orders found for "{{ query }}".</p>
      {% endif %}
    {% endif %}
  </div>

  <div class="card">
    <h2>Flagged Delayed Shipments (Shipped &gt; 7 Days Ago, Not Delivered)</h2>
    {% if delayed_orders %}
      <table>
        <thead>
          <tr><th>Order ID</th><th>Customer</th><th>Phone</th><th>Created</th><th>Courier / AWB</th><th>Items</th></tr>
        </thead>
        <tbody>
          {% for o in delayed_orders %}
          <tr class="flagged-row">
            <td><a href="/?q={{ o.order_id }}">{{ o.order_id }}</a></td>
            <td>{{ o.customer_name }}</td>
            <td>{{ o.customer_phone }}</td>
            <td>{{ o.created_at }}</td>
            <td>{{ o.courier }} / {{ o.awb }}</td>
            <td>{{ o['items'] }}</td>
          </tr>
          {% endfor %}
        </tbody>
      </table>
    {% else %}
      <p class="muted">No delayed shipments.</p>
    {% endif %}
  </div>

  <h2>Open Tickets ({{ open_tickets|length }})</h2>
  {% for t in open_tickets %}
    {% set o = t.latest_order %}
    <div class="card {% if t.multi_open_tickets %}multi-ticket-card{% endif %} {% if o and o.is_delayed %}delayed-card{% endif %}">
      <div>
        <strong>{{ t.ticket_id }}</strong>
        <span class="badge badge-gray">{{ t.channel }}</span>
        <a href="/?q={{ t.customer_phone }}">{{ t.customer_phone }}</a>
        <span class="muted">({{ t.created_at }})</span>
        {% if t.multi_open_tickets %}
          <span class="badge badge-amber">&gt;1 OPEN TICKET</span>
        {% endif %}
        {% if o and o.is_delayed %}
          <span class="badge badge-red">LATEST ORDER SHIPPED &gt; 7D AGO</span>
        {% endif %}
      </div>
      <p><strong>Message:</strong> {{ t.message }}</p>
      {% if o %}
        <p class="muted">
          <strong>Latest order:</strong> {{ o.order_id }} | {{ o.status }} |
          {{ o.courier or "no courier" }} / {{ o.awb or "no AWB" }} |
          {{ o['items'] }} (₹{{ o.total }}) | {{ o.created_at }}
        </p>
      {% else %}
        <p class="muted">No orders found for this phone.</p>
      {% endif %}
      <label class="muted" for="reply-{{ t.ticket_id }}">Suggested reply (editable, draft only):</label>
      <textarea id="reply-{{ t.ticket_id }}">{{ t.suggested_reply }}</textarea>
    </div>
  {% endfor %}
</body>
</html>
"""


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

    return render_template_string(
        PAGE_TEMPLATE,
        query=query,
        matched_phone=matched_phone,
        search_orders=search_orders,
        open_tickets=ctx["open_tickets"],
        delayed_orders=ctx["delayed_orders"],
        multi_open_phones=ctx["multi_open_phones"],
    )


if __name__ == "__main__":
    ensure_db_ready()
    app.run(debug=True, port=5000)
