"""
budget_core.py

Core logic for the Budget Tracker.

This module contains all data handling, calculations and file reading/writing.
It has NO user-interface code, so the text-based version (budget_cli.py) and
the GUI version (budget_gui.py) both import and share it.

GenAI acknowledgement: Claude (Anthropic) was used only to review this code.
"""

from __future__ import annotations

import csv
import json
import math
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

VALID_KINDS = ("income", "expense")
SORT_FIELDS = ("date", "amount", "category", "id")
DEFAULT_FILE = "budget_data.json"


# Validation helpers

def parse_date(text: str) -> date:
    """Convert 'YYYY-MM-DD' to a date, raising ValueError with a clear message."""
    try:
        return datetime.strptime(str(text).strip(), "%Y-%m-%d").date()
    except ValueError:
        raise ValueError("Date must be in YYYY-MM-DD format (e.g. 2026-11-04).") from None


def parse_amount(value) -> float:
    """Convert a value to a positive, finite amount rounded to 2 decimals."""
    try:
        amount = round(float(value), 2)
    except (TypeError, ValueError):
        raise ValueError("Amount must be a number.") from None
    if not math.isfinite(amount) or amount <= 0:
        raise ValueError("Amount must be greater than zero.")
    return amount


def parse_kind(value: str) -> str:
    kind = str(value).strip().lower()
    if kind not in VALID_KINDS:
        raise ValueError("Type must be 'income' or 'expense'.")
    return kind


def parse_category(value: str) -> str:
    category = str(value).strip().title()
    if not category:
        raise ValueError("Category cannot be empty.")
    return category

# Data model
@dataclass
class Transaction:
    id: int
    date: date
    kind: str          # "income" or "expense"
    category: str
    amount: float
    description: str = ""

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "date": self.date.isoformat(),
            "kind": self.kind,
            "category": self.category,
            "amount": self.amount,
            "description": self.description,
        }

    @staticmethod
    def from_dict(data: dict) -> "Transaction":
        return Transaction(
            id=int(data["id"]),
            date=parse_date(data["date"]),
            kind=parse_kind(data["kind"]),
            category=parse_category(data["category"]),
            amount=parse_amount(data["amount"]),
            description=str(data.get("description", "")),
        )

# Tracker

class BudgetTracker:
    """Holds transactions (a list) and category budgets (a dict)."""

    def __init__(self, filepath: str = DEFAULT_FILE):
        self.filepath = Path(filepath)
        self.transactions: list[Transaction] = []
        self.budgets: dict[str, float] = {}   # category -> monthly limit
        self._next_id = 1

    def add_transaction(self, date_text, amount, kind, category, description="") -> Transaction:
        t = Transaction(
            id=self._next_id,
            date=parse_date(date_text),
            kind=parse_kind(kind),
            category=parse_category(category),
            amount=parse_amount(amount),
            description=str(description).strip(),
        )
        self.transactions.append(t)
        self._next_id += 1
        return t

    def find(self, transaction_id: int) -> Transaction:
        for t in self.transactions:
            if t.id == transaction_id:
                return t
        raise KeyError(f"No transaction with id {transaction_id}.")

    def delete_transaction(self, transaction_id: int) -> None:
        self.transactions.remove(self.find(transaction_id))

    def update_transaction(self, transaction_id: int, **changes) -> Transaction:
        """Update any of: date, amount, kind, category, description.
        All values are validated before anything is changed."""
        t = self.find(transaction_id)
        parsers = {
            "date": parse_date,
            "amount": parse_amount,
            "kind": parse_kind,
            "category": parse_category,
            "description": lambda v: str(v).strip(),
        }
        validated = {}
        for field, value in changes.items():
            if field not in parsers:
                raise ValueError(f"Cannot update field '{field}'.")
            validated[field] = parsers[field](value)
        for field, value in validated.items():
            setattr(t, field, value)
        return t

    def get_transactions(self, kind=None, category=None, month=None,
                         start=None, end=None, keyword=None,
                         sort_by="date", reverse=False) -> list[Transaction]:
        """Return transactions matching all supplied filters, sorted.

        month   -- 'YYYY-MM' string
        start/end -- 'YYYY-MM-DD' strings (inclusive)
        keyword -- case-insensitive match on description or category
        """
        if sort_by not in SORT_FIELDS:
            raise ValueError(f"sort_by must be one of {SORT_FIELDS}.")
        start_d = parse_date(start) if start else None
        end_d = parse_date(end) if end else None
        cat = parse_category(category) if category else None
        kw = keyword.strip().lower() if keyword else None

        result = []
        for t in self.transactions:
            if kind and t.kind != kind:
                continue
            if cat and t.category != cat:
                continue
            if month and t.date.isoformat()[:7] != month:
                continue
            if start_d and t.date < start_d:
                continue
            if end_d and t.date > end_d:
                continue
            if kw and kw not in t.description.lower() and kw not in t.category.lower():
                continue
            result.append(t)
        result.sort(key=lambda t: (getattr(t, sort_by), t.id), reverse=reverse)
        return result

    def totals(self, month=None) -> dict:
        income = sum(t.amount for t in self.get_transactions(kind="income", month=month))
        expense = sum(t.amount for t in self.get_transactions(kind="expense", month=month))
        return {"income": round(income, 2),
                "expense": round(expense, 2),
                "balance": round(income - expense, 2)}

    def category_totals(self, kind="expense", month=None) -> dict[str, float]:
        """Total per category, largest first."""
        totals: dict[str, float] = {}
        for t in self.get_transactions(kind=kind, month=month):
            totals[t.category] = totals.get(t.category, 0.0) + t.amount
        return dict(sorted(((c, round(v, 2)) for c, v in totals.items()),
                           key=lambda item: item[1], reverse=True))

    def monthly_summary(self) -> dict[str, dict]:
        """{'YYYY-MM': {'income':..., 'expense':..., 'net':...}} in month order."""
        months: dict[str, dict] = {}
        for t in self.transactions:
            key = t.date.isoformat()[:7]
            m = months.setdefault(key, {"income": 0.0, "expense": 0.0})
            m[t.kind] += t.amount
        return {k: {"income": round(v["income"], 2),
                    "expense": round(v["expense"], 2),
                    "net": round(v["income"] - v["expense"], 2)}
                for k, v in sorted(months.items())}

    def set_budget(self, category, limit) -> None:
        self.budgets[parse_category(category)] = parse_amount(limit)

    def remove_budget(self, category) -> None:
        cat = parse_category(category)
        if cat not in self.budgets:
            raise KeyError(f"No budget set for '{cat}'.")
        del self.budgets[cat]

    def budget_status(self, month: str) -> list[dict]:
        """Compare spending in `month` ('YYYY-MM') with each category budget."""
        spent = self.category_totals("expense", month)
        status = []
        for cat, limit in sorted(self.budgets.items()):
            used = spent.get(cat, 0.0)
            status.append({
                "category": cat,
                "limit": limit,
                "spent": used,
                "remaining": round(limit - used, 2),
                "percent": round(used / limit * 100, 1),
                "over": used > limit,
            })
        return status

    def categories(self) -> list[str]:
        return sorted({t.category for t in self.transactions} | set(self.budgets))

    def save(self) -> None:
        data = {"transactions": [t.to_dict() for t in self.transactions],
                "budgets": self.budgets}
        tmp = self.filepath.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
        tmp.replace(self.filepath)   # avoids a half-written data file

    def load(self) -> None:
        """Load data if the file exists; start empty otherwise."""
        if not self.filepath.exists():
            return
        try:
            data = json.loads(self.filepath.read_text(encoding="utf-8"))
            self.transactions = [Transaction.from_dict(d) for d in data["transactions"]]
            self.budgets = {parse_category(c): parse_amount(v)
                            for c, v in data.get("budgets", {}).items()}
        except (json.JSONDecodeError, KeyError, TypeError, ValueError) as err:
            raise ValueError(f"Data file '{self.filepath}' is corrupt: {err}") from None
        self._next_id = max((t.id for t in self.transactions), default=0) + 1

    def export_csv(self, path: str) -> int:
        """Write all transactions to a CSV file; returns the row count."""
        rows = self.get_transactions(sort_by="date")
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["id", "date", "type", "category", "amount", "description"])
            for t in rows:
                writer.writerow([t.id, t.date.isoformat(), t.kind,
                                 t.category, f"{t.amount:.2f}", t.description])
        return len(rows)
