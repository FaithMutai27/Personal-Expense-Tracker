"""
budget_cli.py

Text-based menu version of the Budget Tracker. All data handling is done
by budget_core.py, which this file imports. Run with: python3 budget_cli.py

GenAI acknowledgement: Claude (Anthropic) was used only to review this code.
"""

from datetime import date

from budget_core import BudgetTracker, SORT_FIELDS

MENU = """
===== BUDGET TRACKER =====
1. Add transaction
2. View / search transactions
3. Edit transaction
4. Delete transaction
5. Summary (totals, categories, months)
6. Set / remove category budget
7. Budget status for a month
8. Export to CSV
0. Save and quit
"""


def ask(prompt: str, default: str = "") -> str:
    suffix = f" [{default}]" if default else ""
    return input(f"{prompt}{suffix}: ").strip() or default


def money(value: float) -> str:
    return f"{value:,.2f}"


def print_transactions(rows) -> None:
    if not rows:
        print("No matching transactions.")
        return
    print(f"\n{'ID':<4} {'Date':<11} {'Type':<8} {'Category':<14} {'Amount':>10}  Description")
    print("-" * 70)
    for t in rows:
        print(f"{t.id:<4} {t.date.isoformat():<11} {t.kind:<8} {t.category:<14} "
              f"{money(t.amount):>10}  {t.description}")
    print(f"({len(rows)} transaction(s))")


def add_transaction(tracker: BudgetTracker) -> None:
    try:
        t = tracker.add_transaction(
            ask("Date (YYYY-MM-DD)", date.today().isoformat()),
            ask("Amount"),
            ask("Type (income/expense)", "expense"),
            ask("Category"),
            ask("Description (optional)"),
        )
        print(f"Added transaction #{t.id}.")
    except ValueError as err:
        print(f"Error: {err}")


def view_transactions(tracker: BudgetTracker) -> None:
    print("Leave a filter blank to skip it.")
    kind = ask("Type (income/expense)") or None
    category = ask("Category") or None
    month = ask("Month (YYYY-MM)") or None
    keyword = ask("Keyword in description/category") or None
    sort_by = ask(f"Sort by {SORT_FIELDS}", "date")
    reverse = ask("Newest/largest first? (y/n)", "y").lower() == "y"
    try:
        print_transactions(tracker.get_transactions(
            kind=kind, category=category, month=month, keyword=keyword,
            sort_by=sort_by, reverse=reverse))
    except ValueError as err:
        print(f"Error: {err}")


def edit_transaction(tracker: BudgetTracker) -> None:
    try:
        t = tracker.find(int(ask("Transaction ID to edit")))
        print("Press Enter to keep the current value.")
        changes = {
            "date": ask("Date", t.date.isoformat()),
            "amount": ask("Amount", f"{t.amount:.2f}"),
            "kind": ask("Type", t.kind),
            "category": ask("Category", t.category),
            "description": ask("Description", t.description),
        }
        tracker.update_transaction(t.id, **changes)
        print("Transaction updated.")
    except (ValueError, KeyError) as err:
        print(f"Error: {err}")


def delete_transaction(tracker: BudgetTracker) -> None:
    try:
        tid = int(ask("Transaction ID to delete"))
        t = tracker.find(tid)
        if ask(f"Delete '{t.description or t.category}' ({money(t.amount)})? (y/n)", "n").lower() == "y":
            tracker.delete_transaction(tid)
            print("Deleted.")
    except (ValueError, KeyError) as err:
        print(f"Error: {err}")


def show_summary(tracker: BudgetTracker) -> None:
    tot = tracker.totals()
    print(f"\nIncome:  {money(tot['income'])}\nExpense: {money(tot['expense'])}"
          f"\nBalance: {money(tot['balance'])}")
    print("\nExpenses by category:")
    for cat, amount in tracker.category_totals("expense").items():
        print(f"  {cat:<14} {money(amount):>12}")
    print("\nBy month:")
    for month, m in tracker.monthly_summary().items():
        print(f"  {month}  in {money(m['income']):>10}  out {money(m['expense']):>10}"
              f"  net {money(m['net']):>10}")


def manage_budget(tracker: BudgetTracker) -> None:
    try:
        action = ask("(s)et or (r)emove a budget", "s").lower()
        category = ask("Category")
        if action == "r":
            tracker.remove_budget(category)
            print("Budget removed.")
        else:
            tracker.set_budget(category, ask("Monthly limit"))
            print("Budget set.")
    except (ValueError, KeyError) as err:
        print(f"Error: {err}")


def show_budget_status(tracker: BudgetTracker) -> None:
    month = ask("Month (YYYY-MM)", date.today().isoformat()[:7])
    status = tracker.budget_status(month)
    if not status:
        print("No budgets set yet (use option 6).")
        return
    print(f"\n{'Category':<14} {'Limit':>10} {'Spent':>10} {'Left':>10} {'Used':>7}")
    for s in status:
        flag = "  OVER BUDGET!" if s["over"] else ""
        print(f"{s['category']:<14} {money(s['limit']):>10} {money(s['spent']):>10} "
              f"{money(s['remaining']):>10} {s['percent']:>6}%{flag}")


def export_csv(tracker: BudgetTracker) -> None:
    path = ask("CSV file name", "budget_export.csv")
    try:
        print(f"Exported {tracker.export_csv(path)} transaction(s) to {path}.")
    except OSError as err:
        print(f"Error: {err}")


def main() -> None:
    tracker = BudgetTracker()
    try:
        tracker.load()
    except ValueError as err:
        print(f"Warning: {err}\nStarting with an empty tracker.")

    actions = {
        "1": add_transaction, "2": view_transactions, "3": edit_transaction,
        "4": delete_transaction, "5": show_summary, "6": manage_budget,
        "7": show_budget_status, "8": export_csv,
    }
    while True:
        print(MENU)
        choice = ask("Choose an option")
        if choice == "0":
            tracker.save()
            print("Data saved. Goodbye!")
            break
        action = actions.get(choice)
        if action:
            action(tracker)
            tracker.save()   # save after every change so nothing is lost
        else:
            print("Please choose a number from the menu.")


if __name__ == "__main__":
    main()
