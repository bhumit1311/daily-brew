"""SQLite storage, phone normalization, search queries, and flag logic."""

import csv
import os
import re
import sqlite3
import tempfile
from datetime import date, datetime
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
# Vercel serverless functions are read-only outside temp storage (/tmp).
DEFAULT_DB_PATH = (
    Path(tempfile.gettempdir()) / "orders.db"
    if os.getenv("VERCEL")
    else BASE_DIR / "orders.db"
)
DEFAULT_ORDERS_CSV = BASE_DIR / "orders.csv"
DEFAULT_TICKETS_CSV = BASE_DIR / "tickets.csv"


def normalize_phone(phone: str) -> str:
    """Normalize an Indian phone string by stripping spaces, punctuation, +91, and leading 0."""
    cleaned = re.sub(r"[\s\-().]+", "", (phone or "").strip())
    if cleaned.startswith("+91"):
        cleaned = cleaned[3:]
    cleaned = cleaned.lstrip("0")
    if cleaned.startswith("91") and len(cleaned) == 12:
        cleaned = cleaned[2:]
    return cleaned


def is_order_delayed(order: dict, today: date | None = None) -> bool:
    """Return True if order is shipped more than 7 days ago and not yet delivered.

    Uses `created_at` as the reference timestamp because orders.csv does not have
    a separate `shipped_at` column. Strictly `> 7` days (so 7 days exactly is False).
    """
    if (order.get("status") or "").lower() != "shipped":
        return False
    ref_day = today if today is not None else date.today()
    order_day = datetime.fromisoformat(order["created_at"]).date()
    return (ref_day - order_day).days > 7


def get_multi_open_ticket_phones(tickets: list[dict]) -> set[str]:
    """Return normalized phone numbers with more than 1 open ticket."""
    counts: dict[str, int] = {}
    for ticket in tickets:
        if (ticket.get("status") or "").lower() == "open":
            phone = normalize_phone(ticket.get("customer_phone", ""))
            counts[phone] = counts.get(phone, 0) + 1
    return {phone for phone, count in counts.items() if count > 1}


def init_db(
    db_path: Path = DEFAULT_DB_PATH,
    orders_csv: Path = DEFAULT_ORDERS_CSV,
    tickets_csv: Path = DEFAULT_TICKETS_CSV,
) -> None:
    """Create SQLite tables, indexes, and load orders.csv and tickets.csv."""
    conn = sqlite3.connect(db_path)
    try:
        cur = conn.cursor()
        cur.execute("DROP TABLE IF EXISTS orders")
        cur.execute("DROP TABLE IF EXISTS tickets")

        cur.execute(
            """
            CREATE TABLE orders (
                order_id TEXT PRIMARY KEY,
                customer_phone TEXT NOT NULL,
                customer_name TEXT NOT NULL,
                created_at TEXT NOT NULL,
                status TEXT NOT NULL,
                courier TEXT NOT NULL,
                awb TEXT NOT NULL,
                pincode TEXT NOT NULL,
                items TEXT NOT NULL,
                total INTEGER NOT NULL
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE tickets (
                ticket_id TEXT PRIMARY KEY,
                customer_phone TEXT NOT NULL,
                created_at TEXT NOT NULL,
                channel TEXT NOT NULL,
                message TEXT NOT NULL,
                status TEXT NOT NULL
            )
            """
        )

        # Indexes requested on customer_phone, order_id, awb, plus composite lookup indexes.
        cur.execute("CREATE INDEX idx_orders_customer_phone ON orders (customer_phone)")
        cur.execute("CREATE INDEX idx_orders_phone_created ON orders (customer_phone, created_at)")
        cur.execute("CREATE INDEX idx_orders_status_created ON orders (status, created_at)")
        cur.execute("CREATE INDEX idx_orders_order_id ON orders (order_id)")
        cur.execute("CREATE INDEX idx_orders_awb ON orders (awb)")
        cur.execute("CREATE INDEX idx_tickets_customer_phone ON tickets (customer_phone)")

        with open(orders_csv, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            order_rows = [
                (
                    row["order_id"].strip(),
                    normalize_phone(row["customer_phone"]),
                    row["customer_name"].strip(),
                    row["created_at"].strip(),
                    row["status"].strip().lower(),
                    row["courier"].strip(),
                    row["awb"].strip(),
                    row["pincode"].strip(),
                    row["items"].strip(),
                    int(row["total"]),
                )
                for row in reader
            ]
        cur.executemany(
            "INSERT INTO orders VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            order_rows,
        )

        with open(tickets_csv, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            ticket_rows = [
                (
                    row["ticket_id"].strip(),
                    normalize_phone(row["customer_phone"]),
                    row["created_at"].strip(),
                    row["channel"].strip().lower(),
                    row["message"].strip(),
                    row["status"].strip().lower(),
                )
                for row in reader
            ]
        cur.executemany(
            "INSERT INTO tickets VALUES (?, ?, ?, ?, ?, ?)",
            ticket_rows,
        )
        conn.commit()
    finally:
        conn.close()


def _get_conn(db_path: Path = DEFAULT_DB_PATH) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def search_customer_orders(
    query: str,
    db_path: Path = DEFAULT_DB_PATH,
) -> tuple[str | None, list[dict]]:
    """Look up phone, order ID, or AWB and return (matched_phone, customer orders newest first)."""
    raw_q = (query or "").strip()
    if not raw_q:
        return None, []

    upper_q = raw_q.upper()
    norm_phone = normalize_phone(raw_q)

    conn = _get_conn(db_path)
    try:
        # 1. Try order_id or awb exact match using indexes (inputs normalized to uppercase).
        row = conn.execute(
            "SELECT customer_phone FROM orders WHERE order_id = ? OR awb = ? LIMIT 1",
            (upper_q, upper_q),
        ).fetchone()
        phone = row["customer_phone"] if row else norm_phone

        orders = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM orders WHERE customer_phone = ? ORDER BY created_at DESC",
                (phone,),
            ).fetchall()
        ]
        return (phone if orders else None), orders
    finally:
        conn.close()


def get_open_tickets_with_context(
    db_path: Path = DEFAULT_DB_PATH,
    today: date | None = None,
) -> dict:
    """Load open tickets, each customer's latest order, and flag summaries using SQL."""
    ref_day = today if today is not None else date.today()
    today_str = ref_day.isoformat()
    conn = _get_conn(db_path)
    try:
        multi_open_phones = {
            r["customer_phone"]
            for r in conn.execute(
                "SELECT customer_phone FROM tickets WHERE status = 'open' "
                "GROUP BY customer_phone HAVING COUNT(*) > 1"
            ).fetchall()
        }

        open_tickets = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM tickets WHERE status = 'open' ORDER BY created_at DESC"
            ).fetchall()
        ]

        # Flag orders shipped strictly more than 7 days before `today`.
        delayed_orders = []
        for r in conn.execute(
            "SELECT * FROM orders WHERE status = 'shipped' AND date(created_at) < date(?, '-7 days') "
            "ORDER BY created_at DESC",
            (today_str,),
        ).fetchall():
            order = dict(r)
            order["is_delayed"] = True
            delayed_orders.append(order)

        # Fetch only the newest order for each phone that has an open ticket.
        latest_by_phone: dict[str, dict] = {}
        open_phones = sorted({t["customer_phone"] for t in open_tickets})
        if open_phones:
            placeholders = ",".join("?" for _ in open_phones)
            sql = (
                "SELECT order_id, customer_phone, customer_name, created_at, status, "
                "courier, awb, pincode, items, total "
                "FROM ("
                "  SELECT *, ROW_NUMBER() OVER ("
                "    PARTITION BY customer_phone ORDER BY created_at DESC"
                "  ) AS rn "
                f"  FROM orders WHERE customer_phone IN ({placeholders})"
                ") WHERE rn = 1"
            )
            for r in conn.execute(sql, open_phones).fetchall():
                order = dict(r)
                order["is_delayed"] = is_order_delayed(order, today=ref_day)
                latest_by_phone[order["customer_phone"]] = order

        for ticket in open_tickets:
            phone = ticket["customer_phone"]
            ticket["latest_order"] = latest_by_phone.get(phone)
            ticket["multi_open_tickets"] = phone in multi_open_phones

        return {
            "open_tickets": open_tickets,
            "delayed_orders": delayed_orders,
            "multi_open_phones": multi_open_phones,
        }
    finally:
        conn.close()


if __name__ == "__main__":
    init_db()
    print("Loaded orders.csv and tickets.csv into orders.db")
