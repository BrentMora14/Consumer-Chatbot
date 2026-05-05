"""
seed_data.py
Run once to create and populate data/insights.db with realistic P&G-like data.

Usage:
    python seed_data.py
"""

import os
import random
import sqlite3
from datetime import date, timedelta

from faker import Faker

fake = Faker()
random.seed(42)

DB_PATH = os.path.join("data", "insights.db")

# ---------------------------------------------------------------------------
# Products catalog — realistic P&G brands and SKUs
# ---------------------------------------------------------------------------
PRODUCTS = [
    # (name, brand, category, price_usd)
    ("Tide Original Liquid Detergent 64oz",     "Tide",      "Laundry",   12.99),
    ("Tide Pods 3-in-1 42ct",                   "Tide",      "Laundry",   19.99),
    ("Tide Free & Gentle 100oz",                "Tide",      "Laundry",   15.49),
    ("Olay Regenerist Micro-Sculpting Cream",   "Olay",      "Skincare",  28.99),
    ("Olay Total Effects 7-in-1 Moisturizer",   "Olay",      "Skincare",  19.99),
    ("Olay Vitamin C Brightening Serum",        "Olay",      "Skincare",  24.99),
    ("Gillette Fusion5 Razor",                  "Gillette",  "Grooming",  11.99),
    ("Gillette Mach3 Refill 8ct",               "Gillette",  "Grooming",   9.49),
    ("Gillette SkinGuard Sensitive Razor",      "Gillette",  "Grooming",  12.49),
    ("Pampers Swaddlers Size 1 198ct",          "Pampers",   "Baby Care", 44.99),
    ("Pampers Pure Protection Size 3 62ct",     "Pampers",   "Baby Care", 29.99),
    ("Pampers Baby Dry Size 4 112ct",           "Pampers",   "Baby Care", 34.99),
    ("Head & Shoulders Classic Clean 23.7oz",   "Head & Shoulders", "Hair Care", 8.99),
    ("Head & Shoulders Smooth & Silky 13.5oz",  "Head & Shoulders", "Hair Care", 7.49),
    ("Pantene Pro-V Repair & Protect Shampoo",  "Pantene",   "Hair Care",  6.99),
    ("Pantene Daily Moisture Renewal Conditioner", "Pantene", "Hair Care", 6.99),
    ("Febreze Air Freshener Linen & Sky",       "Febreze",   "Home Care",  5.49),
    ("Febreze Unstopables Touch Fabric Spray",  "Febreze",   "Home Care",  6.99),
    ("Crest 3D Whitestrips Professional",       "Crest",     "Oral Care", 39.99),
    ("Crest Pro-Health Advanced Toothpaste",    "Crest",     "Oral Care",  5.99),
]

REGIONS = ["North America", "Latin America", "Europe", "Asia Pacific", "Africa & Middle East"]

SENTIMENTS = {
    5: "positive",
    4: "positive",
    3: "neutral",
    2: "negative",
    1: "negative",
}

REVIEW_TEMPLATES = {
    "positive": [
        "Really love this product. Works better than expected.",
        "Great value for money. Will definitely buy again.",
        "Highly recommend. My whole family uses it now.",
        "Exceeded my expectations. Fast shipping too.",
        "Best {brand} product I've tried. Amazing results.",
    ],
    "neutral": [
        "It's okay. Does what it says but nothing special.",
        "Average product. Neither great nor terrible.",
        "Works fine but a bit expensive for what you get.",
        "Decent quality but I expected more from {brand}.",
        "It gets the job done. Might try other options next time.",
    ],
    "negative": [
        "Not impressed at all. Didn't work as advertised.",
        "Packaging was damaged on arrival and product quality is poor.",
        "Way too expensive for such mediocre results.",
        "Would not recommend. Very disappointed with {brand}.",
        "Stopped using after a week. Caused irritation.",
    ],
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def random_date(start_year: int = 2022, end_year: int = 2024) -> str:
    start = date(start_year, 1, 1)
    end = date(end_year, 12, 31)
    delta = (end - start).days
    return (start + timedelta(days=random.randint(0, delta))).isoformat()


def create_tables(conn: sqlite3.Connection) -> None:
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS products (
            product_id  INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT NOT NULL,
            brand       TEXT NOT NULL,
            category    TEXT NOT NULL,
            price_usd   REAL NOT NULL
        );

        CREATE TABLE IF NOT EXISTS sales (
            sale_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id  INTEGER NOT NULL REFERENCES products(product_id),
            region      TEXT NOT NULL,
            sale_date   DATE NOT NULL,
            units_sold  INTEGER NOT NULL,
            revenue_usd REAL NOT NULL
        );

        CREATE TABLE IF NOT EXISTS reviews (
            review_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id  INTEGER NOT NULL REFERENCES products(product_id),
            rating      INTEGER NOT NULL CHECK(rating BETWEEN 1 AND 5),
            review_text TEXT NOT NULL,
            review_date DATE NOT NULL,
            sentiment   TEXT NOT NULL
        );
    """)
    conn.commit()
    print("✓ Tables created.")


def seed_products(conn: sqlite3.Connection) -> list[int]:
    """Insert products and return their IDs."""
    cursor = conn.cursor()
    product_ids = []
    for name, brand, category, price in PRODUCTS:
        cursor.execute(
            "INSERT INTO products (name, brand, category, price_usd) VALUES (?, ?, ?, ?)",
            (name, brand, category, price),
        )
        product_ids.append(cursor.lastrowid)
    conn.commit()
    print(f"✓ Inserted {len(PRODUCTS)} products.")
    return product_ids


def seed_sales(conn: sqlite3.Connection, product_ids: list[int], n: int = 2000) -> None:
    rows = []
    for _ in range(n):
        pid = random.choice(product_ids)
        # Fetch price to compute revenue
        price = conn.execute(
            "SELECT price_usd FROM products WHERE product_id = ?", (pid,)
        ).fetchone()[0]
        units = random.randint(1, 200)
        region = random.choice(REGIONS)
        sale_date = random_date()
        revenue = round(units * price * random.uniform(0.85, 1.05), 2)  # slight variance
        rows.append((pid, region, sale_date, units, revenue))

    conn.executemany(
        "INSERT INTO sales (product_id, region, sale_date, units_sold, revenue_usd) VALUES (?, ?, ?, ?, ?)",
        rows,
    )
    conn.commit()
    print(f"✓ Inserted {n} sales records.")


def seed_reviews(conn: sqlite3.Connection, product_ids: list[int], n: int = 1000) -> None:
    rows = []
    for _ in range(n):
        pid = random.choice(product_ids)
        brand = conn.execute(
            "SELECT brand FROM products WHERE product_id = ?", (pid,)
        ).fetchone()[0]
        rating = random.choices([1, 2, 3, 4, 5], weights=[5, 10, 15, 35, 35])[0]
        sentiment = SENTIMENTS[rating]
        template = random.choice(REVIEW_TEMPLATES[sentiment])
        review_text = template.format(brand=brand)
        review_date = random_date()
        rows.append((pid, rating, review_text, review_date, sentiment))

    conn.executemany(
        "INSERT INTO reviews (product_id, rating, review_text, review_date, sentiment) VALUES (?, ?, ?, ?, ?)",
        rows,
    )
    conn.commit()
    print(f"✓ Inserted {n} review records.")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    os.makedirs("data", exist_ok=True)

    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
        print("⚠ Existing database removed.")

    conn = sqlite3.connect(DB_PATH)
    try:
        create_tables(conn)
        product_ids = seed_products(conn)
        seed_sales(conn, product_ids)
        seed_reviews(conn, product_ids)
        print(f"\n✅ Database ready at: {DB_PATH}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
