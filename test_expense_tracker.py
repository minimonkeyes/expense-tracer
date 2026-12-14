import argparse
import unittest

import expense_tracker as et


class ExpenseTrackerTests(unittest.TestCase):
    def setUp(self):
        self.db = et.connect(":memory:")
        self.addCleanup(self.db.close)

    def test_parse_amount(self):
        self.assertEqual(et.parse_amount("12.5"), 1250)
        for bad in ("-1", "0", "abc", "1.234", "nan", "inf"):
            with self.assertRaises(argparse.ArgumentTypeError):
                et.parse_amount(bad)

    def test_summary_and_month_filter(self):
        et.add(self.db, 500, "Food", spent_on="2026-11-30")
        et.add(self.db, 250, "food", spent_on="2026-12-01")
        et.add(self.db, 900, "travel", spent_on="2026-12-02")
        self.assertEqual(et.summarise(self.db), [("travel", 900), ("food", 750)])
        self.assertEqual(len(et.fetch(self.db, "2026-12")), 2)

    def test_delete(self):
        new_id = et.add(self.db, 100, "misc")
        self.assertTrue(et.delete(self.db, new_id))
        self.assertFalse(et.delete(self.db, new_id))


if __name__ == "__main__":
    unittest.main()
