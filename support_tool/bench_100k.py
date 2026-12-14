"""Benchmark support_tool SQLite queries on 100,000 synthetic orders in a temp DB."""

from datetime import date, datetime, timedelta
from pathlib import Path
import random
import sqlite3
import sys
import tempfile
import time

# Allow running from either repo root or support_tool/.
sys.path.insert(0, str(Path(__file__).resolve().parent))

from db import get_open_tickets_with_context, search_customer_orders

SEED = 42
ANCHOR = datetime(2026, 12, 14, 12, 0, 0)
TODAY = date(2026, 12, 14)


def build_temp_db(db_path: Path, n_orders: int = 100_000, n_tickets: int = 60) -> tuple[list[str], list[str], list[str]]:
    """Create a temporary SQLite DB with n_orders and n_tickets using db.py's indexes."""
    rng = random.Random(SEED)
    phones = [f"98{i:08d}" for i in range(30_000)]
    statuses = ["delivered", "shipped", "packed", "returned"]
    couriers = [("Delhivery", "DL"), ("BlueDart", "BD"), ("DTDC", "DT")]

    order_rows = []
    sample_phones, sample_ids, sample_awbs = [], [], []
    for i in range(n_orders):
        oid = f"DB{100000 + i}"
        phone = rng.choice(phones)
        days_ago = rng.randint(0, 25)
        created_at = (ANCHOR - timedelta(days=days_ago)).isoformat()
        status = rng.choices(statuses, weights=[55, 18, 17, 10], k=1)[0]
        if status == "packed":
            courier, awb = "", ""
        else:
            courier, prefix = rng.choice(couriers)
            awb = f"{prefix}{1000000 + i}"
        order_rows.append((oid, phone, "Customer", created_at, status, courier, awb, "560034", "Cold Brew 6-pack x1", 540))
        if i % 5000 == 0:
            sample_phones.append(phone)
            sample_ids.append(oid)
            if awb:
                sample_awbs.append(awb)

    ticket_rows = []
    for i in range(n_tickets):
        tid = f"T{1000 + i}"
        phone = sample_phones[i % len(sample_phones)]
        created_at = (ANCHOR - timedelta(days=rng.randint(1, 5))).isoformat()
        ticket_rows.append((tid, phone, created_at, "whatsapp", "where is my order??", "open"))

    conn = sqlite3.connect(db_path)
    try:
        conn.execute(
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
        conn.execute(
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
        conn.execute("CREATE INDEX idx_orders_customer_phone ON orders (customer_phone)")
        conn.execute("CREATE INDEX idx_orders_order_id ON orders (order_id)")
        conn.execute("CREATE INDEX idx_orders_awb ON orders (awb)")
        conn.execute("CREATE INDEX idx_tickets_customer_phone ON tickets (customer_phone)")
        conn.executemany("INSERT INTO orders VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", order_rows)
        conn.executemany("INSERT INTO tickets VALUES (?, ?, ?, ?, ?, ?)", ticket_rows)
        conn.commit()
    finally:
        conn.close()

    return sample_phones[:20], sample_ids[:20], sample_awbs[:20]


def time_calls(fn, args_list) -> float:
    """Return average milliseconds per call across args_list."""
    start = time.perf_counter()
    for arg in args_list:
        fn(arg)
    elapsed_ms = (time.perf_counter() - start) * 1000
    return elapsed_ms / len(args_list)


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp_dir:
        db_path = Path(tmp_dir) / "bench_100k.db"
        phones, oids, awbs = build_temp_db(db_path)

        avg_phone_ms = time_calls(lambda q: search_customer_orders(q, db_path=db_path), phones)
        avg_oid_ms = time_calls(lambda q: search_customer_orders(q, db_path=db_path), oids)
        avg_awb_ms = time_calls(lambda q: search_customer_orders(q, db_path=db_path), awbs)

        t0 = time.perf_counter()
        runs = 5
        for _ in range(runs):
            get_open_tickets_with_context(db_path=db_path, today=TODAY)
        avg_page_ms = ((time.perf_counter() - t0) * 1000) / runs

        print(f"Benchmark DB: 100,000 orders, 60 open tickets (temp dir, seed={SEED})")
        print(f"search_customer_orders by phone ({len(phones)} calls):    {avg_phone_ms:.2f} ms avg")
        print(f"search_customer_orders by order_id ({len(oids)} calls): {avg_oid_ms:.2f} ms avg")
        print(f"search_customer_orders by AWB ({len(awbs)} calls):      {avg_awb_ms:.2f} ms avg")
        print(f"get_open_tickets_with_context ({runs} calls):      {avg_page_ms:.1f} ms avg")


if __name__ == "__main__":
    main()
