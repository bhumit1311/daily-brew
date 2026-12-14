"""Generate realistic orders.csv (~1,000 rows) and tickets.csv (~60 rows) for Daily Brew."""

import csv
import random
from datetime import datetime, timedelta
from pathlib import Path

# Fixed random seed and fixed anchor date so generated CSVs are identical across machines/days.
SEED = 42
ANCHOR_DATE = datetime(2026, 12, 14, 12, 0, 0)

BASE_DIR = Path(__file__).resolve().parent

# Exact 4 sample rows from the assignment PDF (must remain unchanged).
SAMPLE_ORDERS = [
    ["DB10231", "9876500011", "Asha R", "2026-11-20T10:12:00", "shipped", "Delhivery", "DL883201", "560034", "Cold Brew 6-pack x1", "540"],
    ["DB10232", "9876500022", "Rohit K", "2026-11-21T14:40:00", "delivered", "BlueDart", "BD772110", "400050", "Beans 250g x2", "798"],
    ["DB10233", "9876500011", "Asha R", "2026-11-25T09:05:00", "packed", "", "", "560034", "Instant Coffee x3", "747"],
    ["DB10234", "9876500033", "Meera S", "2026-11-18T18:22:00", "returned", "Delhivery", "DL883355", "110017", "Cold Brew 6-pack x1", "540"],
]

# Exact 2 sample ticket rows from the assignment PDF (must remain unchanged).
SAMPLE_TICKETS = [
    ["T501", "9876500011", "2026-11-26T11:00:00", "whatsapp", "where is my order??", "open"],
    ["T502", "9876500033", "2026-11-26T12:30:00", "email", "I never got my coffee, refund please", "open"],
]

FIRST_NAMES = [
    "Aarav", "Vivaan", "Aditya", "Vihaan", "Arjun", "Sai", "Reyansh", "Ayaan",
    "Krishna", "Ishaan", "Ananya", "Diya", "Saanvi", "Aadhya", "Kiara", "Myra",
    "Pari", "Riya", "Kavya", "Neha", "Priya", "Sneha", "Pooja", "Nikhil",
    "Rohan", "Siddharth", "Varun", "Karan", "Rahul", "Amit", "Deepak", "Suresh",
    "Meenakshi", "Lakshmi", "Divya", "Shruti", "Tanvi", "Harsh", "Pranav", "Manish",
]
LAST_INITIALS = list("ABCDEFGHIJKLMNOPQRSTUVWXYZ")

PINCODES = [
    "560034", "560001", "400050", "400001", "110017", "110001",
    "500081", "600001", "411001", "700001", "302001", "380015", "682001",
]

COURIER_PREFIX = {
    "Delhivery": "DL",
    "BlueDart": "BD",
    "DTDC": "DT",
}

CATALOG = [
    ("Cold Brew 6-pack x1", 540),
    ("Cold Brew 6-pack x2", 1080),
    ("Hazelnut Cold Brew 6-pack x1", 570),
    ("Beans 250g x1", 399),
    ("Beans 250g x2", 798),
    ("Beans 500g x1", 749),
    ("Instant Coffee x1", 249),
    ("Instant Coffee x2", 498),
    ("Instant Coffee x3", 747),
]

TICKET_MESSAGES_BY_STATUS = {
    "packed": [
        "my order has been packed, when will it ship?",
        "when will my packed coffee order be dispatched?",
        "still waiting for dispatch details, when does it ship?",
    ],
    "shipped": [
        "where is my order??",
        "tracking hasn't updated, where is my shipment?",
        "still waiting for my order, any delivery update?",
    ],
    "returned": [
        "my order was returned, please process my refund",
        "I never received my order and it shows returned, refund please",
        "order marked returned—can I get a refund?",
    ],
    "delivered": [
        "order shows delivered but one bottle arrived leaking",
        "my coffee arrived damaged, please help",
        "marked delivered but an item is missing from the box",
    ],
}


def _make_customers(rng: random.Random, count: int) -> list[tuple[str, str, str]]:
    """Build a pool of unique (phone, name, pincode) customers."""
    used_phones = {"9876500011", "9876500022", "9876500033"}
    customers = [
        ("9876500011", "Asha R", "560034"),
        ("9876500022", "Rohit K", "400050"),
        ("9876500033", "Meera S", "110017"),
    ]
    while len(customers) < count:
        prefix = rng.choice(["98", "97", "96", "99", "91", "88", "80", "70"])
        phone = prefix + "".join(str(rng.randint(0, 9)) for _ in range(8))
        if phone in used_phones:
            continue
        used_phones.add(phone)
        name = f"{rng.choice(FIRST_NAMES)} {rng.choice(LAST_INITIALS)}"
        pincode = rng.choice(PINCODES)
        customers.append((phone, name, pincode))
    return customers


def _ts(anchor: datetime, days_ago: int, rng: random.Random) -> str:
    """Return an ISO timestamp `days_ago` days before `anchor`."""
    dt = (anchor - timedelta(days=days_ago)).replace(
        hour=rng.randint(8, 21),
        minute=rng.randint(0, 59),
        second=0,
        microsecond=0,
    )
    return dt.isoformat()


def generate_data(total_orders: int = 1000, total_tickets: int = 60) -> None:
    """Generate orders.csv and tickets.csv next to this script."""
    rng = random.Random(SEED)
    anchor = ANCHOR_DATE

    # Pool of 380 customers; reserve index 2 (Meera S) so her latest order remains DB10234 (returned).
    customers = _make_customers(rng, count=380)
    orders = list(SAMPLE_ORDERS)

    next_order_num = 10235
    awb_counter = 890000

    # Keep total delayed shipments around 30:
    # - DB10231 (sample) is already shipped > 7 days ago relative to 2026-12-14 (1)
    # - 29 forced orders shipped 8..15 days ago (29) -> 30 delayed total
    # - 5 forced orders shipped exactly 7 days ago (boundary check, not flagged)
    forced_specs = [("shipped", rng.randint(8, 15)) for _ in range(29)] + [
        ("shipped", 7) for _ in range(5)
    ]

    # Give Asha R (9876500011) 2 extra non-delayed orders (so she has 4 orders total)
    # and give customers[3..14] 4 orders each so repeat customers (3+ orders) are well represented.
    guaranteed_repeat_entries = [
        (("9876500011", "Asha R", "560034"), "delivered", 14),
        (("9876500011", "Asha R", "560034"), "delivered", 3),
    ]
    for cust in customers[3:15]:
        for _ in range(4):
            guaranteed_repeat_entries.append((cust, None, None))

    non_meera_customers = [c for c in customers if c[0] != "9876500033"]

    for idx in range(total_orders - len(SAMPLE_ORDERS)):
        order_id = f"DB{next_order_num + idx}"
        forced_status = None
        forced_days = None

        if idx < len(forced_specs):
            # Assign forced delayed/7-day orders to non-sample customers so Asha/Meera keep clean scenarios.
            phone, name, pincode = rng.choice(customers[3:120])
            forced_status, forced_days = forced_specs[idx]
        elif idx < len(forced_specs) + len(guaranteed_repeat_entries):
            cust, forced_status, forced_days = guaranteed_repeat_entries[idx - len(forced_specs)]
            phone, name, pincode = cust
        else:
            if rng.random() < 0.35:
                phone, name, pincode = rng.choice(non_meera_customers[:80])
            else:
                phone, name, pincode = rng.choice(non_meera_customers)

        if forced_status is not None:
            status, days_ago = forced_status, forced_days
        else:
            status = rng.choices(
                ["delivered", "shipped", "packed", "returned"],
                weights=[55, 18, 17, 10],
                k=1,
            )[0]
            if status == "packed":
                days_ago = rng.randint(0, 3)
            elif status == "shipped":
                # Keep random shipped orders within 0..6 days so total >7d count stays ~30.
                days_ago = rng.randint(0, 6)
            else:
                days_ago = rng.randint(3, 30)

        created_at = _ts(anchor, days_ago, rng)
        if status == "packed":
            courier = ""
            awb = ""
        else:
            courier = rng.choice(list(COURIER_PREFIX.keys()))
            awb_counter += rng.randint(1, 17)
            awb = f"{COURIER_PREFIX[courier]}{awb_counter}"

        item_text, total = rng.choice(CATALOG)
        orders.append([order_id, phone, name, created_at, status, courier, awb, pincode, item_text, str(total)])

    tickets = list(SAMPLE_TICKETS)
    next_ticket_num = 503

    # Several customers with 2+ open tickets (including Asha R 9876500011).
    multi_open_phones = [
        "9876500011",
        customers[3][0], customers[3][0],
        customers[4][0], customers[4][0], customers[4][0],
        customers[5][0], customers[5][0],
        customers[6][0], customers[6][0],
    ]

    # Map each customer phone to their latest order status so ticket messages match reality.
    latest_status_by_phone = {}
    for row in sorted(orders, key=lambda r: r[3], reverse=True):
        latest_status_by_phone.setdefault(row[1], row[4])

    non_meera_phones = [row[1] for row in orders if row[1] != "9876500033"]
    for idx in range(total_tickets - len(SAMPLE_TICKETS)):
        ticket_id = f"T{next_ticket_num + idx}"
        if idx < len(multi_open_phones):
            phone = multi_open_phones[idx]
            status = "open"
        else:
            phone = rng.choice(non_meera_phones[:150])
            status = "open" if rng.random() < 0.6 else "closed"

        channel = rng.choice(["whatsapp", "email", "chat"])
        latest_status = latest_status_by_phone.get(phone, "shipped")
        msg = rng.choice(TICKET_MESSAGES_BY_STATUS[latest_status])
        # Keep generated tickets strictly on or before 2026-12-14.
        created_at = _ts(anchor, rng.randint(1, 6), rng)
        tickets.append([ticket_id, phone, created_at, channel, msg, status])

    orders_path = BASE_DIR / "orders.csv"
    with open(orders_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["order_id", "customer_phone", "customer_name", "created_at", "status", "courier", "awb", "pincode", "items", "total"])
        writer.writerows(orders)

    tickets_path = BASE_DIR / "tickets.csv"
    with open(tickets_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["ticket_id", "customer_phone", "created_at", "channel", "message", "status"])
        writer.writerows(tickets)

    print(f"Generated {len(orders)} orders -> {orders_path.name}")
    print(f"Generated {len(tickets)} tickets -> {tickets_path.name}")


if __name__ == "__main__":
    generate_data()
