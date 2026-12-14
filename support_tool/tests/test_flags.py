"""Unit tests for support tool flags and phone normalization."""

from datetime import date
import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

# Allow running from either support_tool/ or repo root.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from db import (
    DEFAULT_ORDERS_CSV,
    DEFAULT_TICKETS_CSV,
    get_multi_open_ticket_phones,
    get_open_tickets_with_context,
    init_db,
    is_order_delayed,
    normalize_phone,
    search_customer_orders,
)
import app as flask_app

STEP1_BASELINE_JSON = Path(
    r"C:\Users\HP\.gemini\antigravity\brain\1d8f7218-d0ac-4a83-8ce0-6b2089225f3f\scratch\step1_baseline_context.json"
)

FIXED_TODAY = date(2026, 12, 14)


class FlagLogicTests(unittest.TestCase):
    def test_shipped_exactly_7_days_is_not_flagged(self):
        order = {
            "order_id": "DB9001",
            "status": "shipped",
            "created_at": "2026-12-07T10:00:00",
            "courier": "Delhivery",
            "awb": "DL1001",
        }
        self.assertFalse(is_order_delayed(order, today=FIXED_TODAY))

    def test_shipped_just_over_7_days_is_flagged(self):
        order = {
            "order_id": "DB9002",
            "status": "shipped",
            "created_at": "2026-12-06T23:59:00",
            "courier": "BlueDart",
            "awb": "BD1002",
        }
        self.assertTrue(is_order_delayed(order, today=FIXED_TODAY))

    def test_delivered_over_7_days_is_not_flagged(self):
        order = {
            "order_id": "DB9003",
            "status": "delivered",
            "created_at": "2026-12-01T10:00:00",
            "courier": "DTDC",
            "awb": "DT1003",
        }
        self.assertFalse(is_order_delayed(order, today=FIXED_TODAY))

    def test_packed_order_with_no_courier_or_awb_is_not_flagged(self):
        order = {
            "order_id": "DB9004",
            "status": "packed",
            "created_at": "2026-12-01T09:05:00",
            "courier": "",
            "awb": "",
        }
        self.assertFalse(is_order_delayed(order, today=FIXED_TODAY))

    def test_customer_with_1_vs_2_open_tickets(self):
        tickets = [
            {"ticket_id": "T1", "customer_phone": "9876500011", "status": "open"},
            {"ticket_id": "T2", "customer_phone": "+91 98765 00011", "status": "open"},
            {"ticket_id": "T3", "customer_phone": "9876500022", "status": "open"},
            {"ticket_id": "T4", "customer_phone": "09876500022", "status": "closed"},
        ]
        flagged = get_multi_open_ticket_phones(tickets)
        self.assertIn("9876500011", flagged)
        self.assertNotIn("9876500022", flagged)

    def test_normalize_phone_variants(self):
        self.assertEqual(normalize_phone("+91 98765 00011"), "9876500011")
        self.assertEqual(normalize_phone("09876500011"), "9876500011")
        self.assertEqual(normalize_phone("919876500011"), "9876500011")
        self.assertEqual(normalize_phone("98765-00011"), "9876500011")

    def test_rendered_page_shows_items_not_dict_method(self):
        client = flask_app.app.test_client()
        resp = client.get("/?q=DB10231")
        self.assertEqual(resp.status_code, 200)
        html = resp.get_data(as_text=True)
        self.assertNotIn("<built-in method", html)
        self.assertIn("Cold Brew 6-pack", html)

    def test_tickets_t501_t502_and_asha_newest_first(self):
        # Verify Asha's orders are returned newest first (at least 3 orders).
        phone, asha_orders = search_customer_orders("9876500011")
        self.assertEqual(phone, "9876500011")
        self.assertGreaterEqual(len(asha_orders), 3)
        dates = [o["created_at"] for o in asha_orders]
        self.assertEqual(dates, sorted(dates, reverse=True))

        # Verify T501 shows Asha's latest order and T502 shows returned/refund editable reply.
        client = flask_app.app.test_client()
        html = client.get("/").get_data(as_text=True)
        self.assertIn(asha_orders[0]["order_id"], html)
        self.assertIn('id="reply-T502">Hi Meera S, your order DB10234', html)
        self.assertIn("returned to us. Would you like us to arrange a free reshipment or process a full refund?</textarea>", html)

    def test_sql_context_matches_step1_baseline_and_csv_reference(self):
        with tempfile.TemporaryDirectory() as td:
            temp_db = Path(td) / "test_orders.db"
            init_db(db_path=temp_db, orders_csv=DEFAULT_ORDERS_CSV, tickets_csv=DEFAULT_TICKETS_CSV)
            ctx = get_open_tickets_with_context(db_path=temp_db, today=FIXED_TODAY)

        current = {
            "open_tickets": ctx["open_tickets"],
            "delayed_orders": ctx["delayed_orders"],
            "multi_open_phones": sorted(ctx["multi_open_phones"]),
        }

        # Compare against the saved Step 1 baseline JSON dump when present.
        if STEP1_BASELINE_JSON.exists():
            saved = json.loads(STEP1_BASELINE_JSON.read_text(encoding="utf-8"))
            self.assertEqual(current, saved)

        # Also verify against a direct Python reference over the real CSVs (portable).
        with open(DEFAULT_ORDERS_CSV, newline="", encoding="utf-8") as f:
            orders = [
                {
                    "order_id": r["order_id"].strip(),
                    "customer_phone": normalize_phone(r["customer_phone"]),
                    "customer_name": r["customer_name"].strip(),
                    "created_at": r["created_at"].strip(),
                    "status": r["status"].strip().lower(),
                    "courier": r["courier"].strip(),
                    "awb": r["awb"].strip(),
                    "pincode": r["pincode"].strip(),
                    "items": r["items"].strip(),
                    "total": int(r["total"]),
                }
                for r in csv.DictReader(f)
            ]
        with open(DEFAULT_TICKETS_CSV, newline="", encoding="utf-8") as f:
            tickets = [
                {
                    "ticket_id": r["ticket_id"].strip(),
                    "customer_phone": normalize_phone(r["customer_phone"]),
                    "created_at": r["created_at"].strip(),
                    "channel": r["channel"].strip().lower(),
                    "message": r["message"].strip(),
                    "status": r["status"].strip().lower(),
                }
                for r in csv.DictReader(f)
            ]

        orders.sort(key=lambda o: o["created_at"], reverse=True)
        latest_by_phone = {}
        delayed_ref = []
        for o in orders:
            o["is_delayed"] = is_order_delayed(o, today=FIXED_TODAY)
            if o["is_delayed"]:
                delayed_ref.append(o)
            latest_by_phone.setdefault(o["customer_phone"], o)

        multi_ref = get_multi_open_ticket_phones(tickets)
        open_ref = sorted(
            [t for t in tickets if t["status"] == "open"],
            key=lambda t: t["created_at"],
            reverse=True,
        )
        for t in open_ref:
            t["latest_order"] = latest_by_phone.get(t["customer_phone"])
            t["multi_open_tickets"] = t["customer_phone"] in multi_ref

        self.assertEqual(current["open_tickets"], open_ref)
        self.assertEqual(current["delayed_orders"], delayed_ref)
        self.assertEqual(current["multi_open_phones"], sorted(multi_ref))


if __name__ == "__main__":
    unittest.main()
