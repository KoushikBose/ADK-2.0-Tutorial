"""
SQLite database for a Refund Policy system.

Tables:
    1. refund_policies  - Refund rules per product category
    2. customers        - Customer details
    3. orders           - Orders placed by customers
    4. refund_requests  - Refund requests raised against orders

Run this file directly to (re)create the database with sample data:
    python database.py
"""

import os
import sqlite3

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "refund_policy.db")


SCHEMA = """
PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS refund_requests;
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS customers;
DROP TABLE IF EXISTS refund_policies;

-- 1. Refund policy rules per product category
CREATE TABLE refund_policies (
    policy_id           INTEGER PRIMARY KEY AUTOINCREMENT,
    category            TEXT    NOT NULL UNIQUE,
    refund_window_days  INTEGER NOT NULL CHECK (refund_window_days >= 0),
    refund_percentage   REAL    NOT NULL CHECK (refund_percentage BETWEEN 0 AND 100),
    restocking_fee      REAL    NOT NULL DEFAULT 0 CHECK (restocking_fee >= 0),
    requires_receipt    INTEGER NOT NULL DEFAULT 1 CHECK (requires_receipt IN (0, 1)),
    is_refundable       INTEGER NOT NULL DEFAULT 1 CHECK (is_refundable IN (0, 1)),
    conditions          TEXT
);

-- 2. Customers
CREATE TABLE customers (
    customer_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name       TEXT NOT NULL,
    email           TEXT NOT NULL UNIQUE,
    phone           TEXT,
    city            TEXT,
    membership_tier TEXT NOT NULL DEFAULT 'Standard'
                    CHECK (membership_tier IN ('Standard', 'Silver', 'Gold', 'Platinum')),
    joined_date     TEXT NOT NULL
);

-- 3. Orders
CREATE TABLE orders (
    order_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id     INTEGER NOT NULL,
    product_name    TEXT    NOT NULL,
    category        TEXT    NOT NULL,
    quantity        INTEGER NOT NULL CHECK (quantity > 0),
    unit_price      REAL    NOT NULL CHECK (unit_price >= 0),
    total_amount    REAL    NOT NULL CHECK (total_amount >= 0),
    order_date      TEXT    NOT NULL,
    delivery_date   TEXT,
    order_status    TEXT    NOT NULL DEFAULT 'Placed'
                    CHECK (order_status IN ('Placed', 'Shipped', 'Delivered', 'Cancelled', 'Returned')),
    FOREIGN KEY (customer_id) REFERENCES customers (customer_id),
    FOREIGN KEY (category)    REFERENCES refund_policies (category)
);

-- 4. Refund requests
CREATE TABLE refund_requests (
    refund_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id        INTEGER NOT NULL,
    customer_id     INTEGER NOT NULL,
    policy_id       INTEGER NOT NULL,
    request_date    TEXT    NOT NULL,
    reason          TEXT    NOT NULL,
    requested_amount REAL   NOT NULL CHECK (requested_amount >= 0),
    approved_amount REAL             CHECK (approved_amount >= 0),
    status          TEXT    NOT NULL DEFAULT 'Pending'
                    CHECK (status IN ('Pending', 'Approved', 'Rejected', 'Processed')),
    resolution_note TEXT,
    resolved_date   TEXT,
    FOREIGN KEY (order_id)    REFERENCES orders (order_id),
    FOREIGN KEY (customer_id) REFERENCES customers (customer_id),
    FOREIGN KEY (policy_id)   REFERENCES refund_policies (policy_id)
);

CREATE INDEX idx_orders_customer   ON orders (customer_id);
CREATE INDEX idx_refunds_order     ON refund_requests (order_id);
CREATE INDEX idx_refunds_status    ON refund_requests (status);
"""


REFUND_POLICIES = [
    # (category, window_days, refund_%, restocking_fee, requires_receipt, is_refundable, conditions)
    ("Electronics", 15, 100.0, 10.0, 1, 1, "Item must be unopened or defective; original packaging required."),
    ("Clothing",    30, 100.0,  0.0, 1, 1, "Tags must be attached; item unworn and unwashed."),
    ("Furniture",   10,  80.0, 25.0, 1, 1, "20% deduction for assembled items; pickup charges apply."),
    ("Books",        7, 100.0,  0.0, 0, 1, "Refund only if damaged or wrong item delivered."),
    ("Groceries",    2, 100.0,  0.0, 1, 1, "Only for spoiled or expired items reported within 48 hours."),
    ("Gift Cards",   0,   0.0,  0.0, 1, 0, "Gift cards are non-refundable."),
]

CUSTOMERS = [
    # (full_name, email, phone, city, membership_tier, joined_date)
    ("Aarav Sharma",   "aarav.sharma@example.com",   "9876500001", "Mumbai",    "Gold",     "2023-01-15"),
    ("Priya Patel",    "priya.patel@example.com",    "9876500002", "Ahmedabad", "Silver",   "2023-06-20"),
    ("Rohan Das",      "rohan.das@example.com",      "9876500003", "Kolkata",   "Standard", "2024-02-11"),
    ("Sneha Iyer",     "sneha.iyer@example.com",     "9876500004", "Chennai",   "Platinum", "2022-09-05"),
    ("Vikram Singh",   "vikram.singh@example.com",   "9876500005", "Delhi",     "Standard", "2024-08-30"),
    ("Ananya Gupta",   "ananya.gupta@example.com",   "9876500006", "Bengaluru", "Gold",     "2023-11-02"),
]

ORDERS = [
    # (customer_id, product_name, category, qty, unit_price, total, order_date, delivery_date, status)
    (1, "Wireless Headphones",  "Electronics", 1,  2999.0,  2999.0, "2026-11-01", "2026-11-04", "Delivered"),
    (1, "Cotton T-Shirt",       "Clothing",    3,   499.0,  1497.0, "2026-11-10", "2026-11-13", "Delivered"),
    (2, "Office Chair",         "Furniture",   1,  8499.0,  8499.0, "2026-10-20", "2026-10-25", "Delivered"),
    (3, "Python Programming",   "Books",       2,   650.0,  1300.0, "2026-11-18", "2026-11-21", "Delivered"),
    (4, "Smartphone",           "Electronics", 1, 24999.0, 24999.0, "2026-11-05", "2026-11-08", "Returned"),
    (4, "Organic Fruits Box",   "Groceries",   1,   899.0,   899.0, "2026-12-01", "2026-12-02", "Delivered"),
    (5, "Store Gift Card",   "Gift Cards",  1,  2000.0,  2000.0, "2026-11-25", "2026-11-25", "Delivered"),
    (6, "Denim Jacket",         "Clothing",    1,  2499.0,  2499.0, "2026-11-20", "2026-11-23", "Delivered"),
    (6, "Study Table",          "Furniture",   1,  5999.0,  5999.0, "2026-11-28", None,         "Shipped"),
    (2, "Bluetooth Speaker",    "Electronics", 1,  1799.0,  1799.0, "2026-09-10", "2026-09-14", "Delivered"),
]

REFUND_REQUESTS = [
    # (order_id, customer_id, policy_id, request_date, reason, requested, approved, status, note, resolved_date)
    (1, 1, 1, "2026-11-10", "Left earbud not working",          2999.0,  2989.0, "Processed",
     "Defective item; refunded minus restocking fee.",          "2026-11-14"),
    (2, 1, 2, "2026-11-20", "Size too small",                    499.0,   499.0, "Approved",
     "Tags intact; 1 of 3 items returned.",                     "2026-11-22"),
    (3, 2, 3, "2026-11-15", "Chair wobbles after assembly",     8499.0,     None, "Rejected",
     "Request outside 10-day refund window.",                   "2026-11-16"),
    (4, 3, 4, "2026-11-23", "Received wrong edition",           1300.0,     None, "Pending",
     None,                                                      None),
    (5, 4, 1, "2026-11-12", "Screen flickering",               24999.0, 24989.0, "Processed",
     "Verified defect; full refund minus restocking fee.",      "2026-11-15"),
    (6, 4, 5, "2026-12-02", "Fruits spoiled on arrival",         899.0,   899.0, "Approved",
     "Reported within 48 hours with photos.",                   "2026-12-03"),
    (7, 5, 6, "2026-11-27", "Bought by mistake",                2000.0,     0.0, "Rejected",
     "Gift cards are non-refundable.",                          "2026-11-27"),
    (8, 6, 2, "2026-12-01", "Colour different from picture",    2499.0,     None, "Pending",
     None,                                                      None),
]


def get_connection(db_path: str = DB_PATH) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def create_database(db_path: str = DB_PATH) -> None:
    """Create all tables and populate them with sample data."""
    with get_connection(db_path) as conn:
        conn.executescript(SCHEMA)
        conn.executemany(
            """INSERT INTO refund_policies
               (category, refund_window_days, refund_percentage, restocking_fee,
                requires_receipt, is_refundable, conditions)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            REFUND_POLICIES,
        )
        conn.executemany(
            """INSERT INTO customers
               (full_name, email, phone, city, membership_tier, joined_date)
               VALUES (?, ?, ?, ?, ?, ?)""",
            CUSTOMERS,
        )
        conn.executemany(
            """INSERT INTO orders
               (customer_id, product_name, category, quantity, unit_price,
                total_amount, order_date, delivery_date, order_status)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            ORDERS,
        )
        conn.executemany(
            """INSERT INTO refund_requests
               (order_id, customer_id, policy_id, request_date, reason,
                requested_amount, approved_amount, status, resolution_note, resolved_date)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            REFUND_REQUESTS,
        )
        conn.commit()


def show_summary(db_path: str = DB_PATH) -> None:
    with get_connection(db_path) as conn:
        for table in ("refund_policies", "customers", "orders", "refund_requests"):
            count = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            print(f"{table:<16} {count} rows")


if __name__ == "__main__":
    create_database()
    print(f"Database created at: {DB_PATH}\n")
    show_summary()
