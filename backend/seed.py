"""Optional sample data for one account: python seed.py <username>"""
import random
import sys
from datetime import date, timedelta

from db import execute, query

ITEMS = [("Swiggy dinner", "Food", 350), ("Vegetables and milk", "Groceries", 600),
         ("Bus fare", "Transport", 80), ("Electricity bill", "Bills", 1200),
         ("Amazon order", "Shopping", 900), ("Pharmacy", "Health", 300)]

users = query("SELECT id FROM users WHERE username = :n", n=sys.argv[-1].lower())
if len(sys.argv) != 2 or not users:
    raise SystemExit("Register in the app first, then: python seed.py <username>")
for n in range(180):
    name, category, base = random.choice(ITEMS)
    execute("INSERT INTO expenses (user_id, date, description, amount, category, auto) "
            "VALUES (:u, :d, :n, :a, :c, 0)", u=users[0]["id"], n=name, c=category,
            d=(date.today() - timedelta(days=n)).isoformat(), a=round(base * random.uniform(.6, 1.4)))
print("Sample data added.")
