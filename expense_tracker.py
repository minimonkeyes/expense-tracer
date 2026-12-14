#!/usr/bin/env python3
"""A small command-line expense tracker backed by SQLite."""
import argparse
import csv
import sqlite3
import sys
from contextlib import closing
from datetime import date
from decimal import Decimal, InvalidOperation

SCHEMA = """
CREATE TABLE IF NOT EXISTS expenses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    spent_on TEXT NOT NULL,
    category TEXT NOT NULL,
    pence INTEGER NOT NULL CHECK (pence > 0),
    note TEXT NOT NULL DEFAULT ''
)
"""


def parse_amount(text):
    """Convert '12.50' to 1250 pence, avoiding float rounding errors."""
    try:
        value = Decimal(text)
        if not value.is_finite() or not 0 < value <= 1_000_000_000:
            raise ValueError
        if value != value.quantize(Decimal("0.01")):
            raise ValueError
    except (InvalidOperation, ValueError):
        raise argparse.ArgumentTypeError(f"invalid amount: {text!r}")
    return int(value * 100)


def parse_date(text):
    try:
        return date.fromisoformat(text).isoformat()
    except ValueError:
        raise argparse.ArgumentTypeError(f"use YYYY-MM-DD, not {text!r}")


def parse_month(text):
    parse_date(f"{text}-01")
    return text


def money(pence):
    return f"£{pence // 100:,}.{pence % 100:02d}"


def connect(path):
    db = sqlite3.connect(path)
    db.execute(SCHEMA)
    return db


def add(db, pence, category, note="", spent_on=None):
    with db:
        cursor = db.execute(
            "INSERT INTO expenses (spent_on, category, pence, note) VALUES (?, ?, ?, ?)",
            (spent_on or date.today().isoformat(), category.strip().lower(), pence, note),
        )
    return cursor.lastrowid


def fetch(db, month=None):
    query = "SELECT id, spent_on, category, pence, note FROM expenses"
    params = ()
    if month:
        query += " WHERE substr(spent_on, 1, 7) = ?"
        params = (month,)
    return db.execute(query + " ORDER BY spent_on, id", params).fetchall()


def summarise(db, month=None):
    totals = {}
    for _, _, category, pence, _ in fetch(db, month):
        totals[category] = totals.get(category, 0) + pence
    return sorted(totals.items(), key=lambda item: -item[1])


def delete(db, expense_id):
    with db:
        return db.execute("DELETE FROM expenses WHERE id = ?", (expense_id,)).rowcount > 0


def export_csv(db, path, month=None):
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["id", "date", "category", "amount", "note"])
        for row_id, spent_on, category, pence, note in fetch(db, month):
            writer.writerow([row_id, spent_on, category, f"{pence / 100:.2f}", note])


def build_parser():
    parser = argparse.ArgumentParser(description="Track your expenses.")
    parser.add_argument("--db", default="expenses.db", help="database file")
    commands = parser.add_subparsers(dest="command", required=True)

    p = commands.add_parser("add", help="record an expense")
    p.add_argument("amount", type=parse_amount)
    p.add_argument("category")
    p.add_argument("-n", "--note", default="")
    p.add_argument("-d", "--date", type=parse_date)

    for name, text in (("list", "show expenses"), ("summary", "totals by category")):
        p = commands.add_parser(name, help=text)
        p.add_argument("-m", "--month", type=parse_month, help="YYYY-MM")

    p = commands.add_parser("delete", help="remove an expense")
    p.add_argument("id", type=int)

    p = commands.add_parser("export", help="save to CSV")
    p.add_argument("path")
    p.add_argument("-m", "--month", type=parse_month, help="YYYY-MM")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    with closing(connect(args.db)) as db:
        if args.command == "add":
            new_id = add(db, args.amount, args.category, args.note, args.date)
            print(f"Added expense #{new_id}: {money(args.amount)}")
        elif args.command == "list":
            rows = fetch(db, args.month)
            for row_id, spent_on, category, pence, note in rows:
                print(f"{row_id:>4}  {spent_on}  {category:<15}{money(pence):>12}  {note}")
            if not rows:
                print("No expenses found.")
        elif args.command == "summary":
            totals = summarise(db, args.month)
            grand_total = sum(pence for _, pence in totals)
            for category, pence in totals:
                bar = "#" * round(20 * pence / grand_total)
                print(f"{category:<15}{money(pence):>12}  {bar}")
            print(f"{'TOTAL':<15}{money(grand_total):>12}")
        elif args.command == "delete":
            if not delete(db, args.id):
                print(f"No expense #{args.id}", file=sys.stderr)
                return 1
            print(f"Deleted expense #{args.id}")
        elif args.command == "export":
            export_csv(db, args.path, args.month)
            print(f"Exported to {args.path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
