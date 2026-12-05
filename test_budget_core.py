"""
test_budget_core.py

Unit tests for budget_core.py, covering validation, adding, updating,
deleting, totals, category summaries and filtering of transactions.
Run with: python3 -m unittest -v

GenAI acknowledgement: Claude (Anthropic) was used only to review this code.
"""

import tempfile
import unittest
from pathlib import Path

from budget_core import BudgetTracker


class BudgetCoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "data.json"
        self.t = BudgetTracker(self.path)
        self.t.add_transaction("2026-10-01", 3000, "income", "salary", "October pay")
        self.t.add_transaction("2026-10-05", 120.50, "expense", "food", "Groceries")
        self.t.add_transaction("2026-10-12", 60, "expense", "transport", "Matatu pass")
        self.t.add_transaction("2026-11-02", 80, "expense", "food", "Restaurant")

    def tearDown(self):
        self.tmp.cleanup()

    # --- validation
    def test_invalid_inputs_rejected(self):
        for args in [("2026-13-01", 10, "expense", "x"),   
                     ("2026-10-01", -5, "expense", "x"),   
                     ("2026-10-01", "abc", "expense", "x"),  
                     ("2026-10-01", 10, "gift", "x"),      
                     ("2026-10-01", 10, "expense", "  ")]:  
            with self.assertRaises(ValueError):
                self.t.add_transaction(*args)

    def test_category_normalised(self):
        self.assertEqual(self.t.transactions[1].category, "Food")

    # --- totals / summaries
    def test_totals(self):
        self.assertEqual(self.t.totals(), {"income": 3000, "expense": 260.5, "balance": 2739.5})
        self.assertEqual(self.t.totals(month="2026-11")["expense"], 80)

    def test_category_totals_sorted_largest_first(self):
        self.assertEqual(list(self.t.category_totals().items()),
                         [("Food", 200.5), ("Transport", 60.0)])

    def test_monthly_summary(self):
        s = self.t.monthly_summary()
        self.assertEqual(list(s), ["2026-10", "2026-11"])
        self.assertEqual(s["2026-10"]["net"], 2819.5)

    # --- search / sort
    def test_keyword_and_filters(self):
        self.assertEqual(len(self.t.get_transactions(keyword="restaurant")), 1)
        self.assertEqual(len(self.t.get_transactions(kind="expense", category="food")), 2)
        self.assertEqual(len(self.t.get_transactions(start="2026-10-05", end="2026-10-12")), 2)

    def test_sorting(self):
        amounts = [x.amount for x in self.t.get_transactions(sort_by="amount", reverse=True)]
        self.assertEqual(amounts, sorted(amounts, reverse=True))
        with self.assertRaises(ValueError):
            self.t.get_transactions(sort_by="colour")

    # --- edit / delete
    def test_update_and_delete(self):
        self.t.update_transaction(2, amount="130")
        self.assertEqual(self.t.find(2).amount, 130)
        with self.assertRaises(ValueError):
            self.t.update_transaction(2, amount="-1")
        self.assertEqual(self.t.find(2).amount, 130)  
        self.t.delete_transaction(2)
        with self.assertRaises(KeyError):
            self.t.find(2)

    # --- budgets
    def test_budget_status(self):
        self.t.set_budget("food", 100)
        status = self.t.budget_status("2026-10")[0]
        self.assertTrue(status["over"])
        self.assertEqual(status["remaining"], -20.5)
        self.assertFalse(self.t.budget_status("2026-11")[0]["over"])
        with self.assertRaises(KeyError):
            self.t.remove_budget("nothing")

    # --- persistence
    def test_save_and_load_roundtrip(self):
        self.t.set_budget("food", 150)
        self.t.save()
        other = BudgetTracker(self.path)
        other.load()
        self.assertEqual(len(other.transactions), 4)
        self.assertEqual(other.budgets, {"Food": 150})
        new = other.add_transaction("2026-11-03", 5, "expense", "misc")
        self.assertEqual(new.id, 5)   # ids continue, no clashes

    def test_corrupt_file_detected(self):
        self.path.write_text("{not json", encoding="utf-8")
        with self.assertRaises(ValueError):
            BudgetTracker(self.path).load()

    def test_export_csv(self):
        out = Path(self.tmp.name) / "out.csv"
        self.assertEqual(self.t.export_csv(str(out)), 4)
        self.assertEqual(len(out.read_text(encoding="utf-8").splitlines()), 5)


if __name__ == "__main__":
    unittest.main()
