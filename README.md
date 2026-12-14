# Expense Tracker CLI

Record, review and export your spending from the terminal. Needs Python 3.8+ and no third-party packages.

## Usage

```bash
python expense_tracker.py add 12.50 food --note "Lunch"
python expense_tracker.py add 40 travel --date 2026-12-01
python expense_tracker.py list --month 2026-12
python expense_tracker.py summary
python expense_tracker.py delete 1
python expense_tracker.py export december.csv --month 2026-12
```

Data is stored in `expenses.db` in the current folder. To use another file, put `--db path` before the command.

## Design notes

- Amounts are stored as whole pence to avoid floating-point errors.
- SQL queries are parameterised.

## Tests

```bash
python -m unittest
```
