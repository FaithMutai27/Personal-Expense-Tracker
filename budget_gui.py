"""
budget_gui.py

Graphical (Tkinter) version of the Budget Tracker. All data handling is done
by budget_core.py, which this file imports. Run with: python3 budget_gui.py

GenAI acknowledgement: Claude (Anthropic) was used only to review this code.
"""

"""GUI (Tkinter) Budget Tracker. Run: python budget_gui.py

Uses exactly the same core logic (budget_core.py) as the text version.
"""

import tkinter as tk
from datetime import date
from tkinter import filedialog, messagebox, ttk

from budget_core import BudgetTracker


class BudgetApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Budget Tracker")
        self.geometry("900x600")
        self.minsize(800, 520)

        self.tracker = BudgetTracker()
        try:
            self.tracker.load()
        except ValueError as err:
            messagebox.showwarning("Load problem", f"{err}\n\nStarting empty.")

        self.selected_id = None
        self._build_ui()
        self.refresh_all()
        self.protocol("WM_DELETE_WINDOW", self.on_close)

    # ------------------------------------------------------------------ UI
    def _build_ui(self):
        notebook = ttk.Notebook(self)
        notebook.pack(fill="both", expand=True, padx=8, pady=8)
        self.tab_tx = ttk.Frame(notebook)
        self.tab_sum = ttk.Frame(notebook)
        self.tab_bud = ttk.Frame(notebook)
        notebook.add(self.tab_tx, text="Transactions")
        notebook.add(self.tab_sum, text="Summary")
        notebook.add(self.tab_bud, text="Budgets")
        self._build_transactions_tab()
        self._build_summary_tab()
        self._build_budgets_tab()
        self.status = tk.StringVar()
        ttk.Label(self, textvariable=self.status, anchor="w").pack(fill="x", padx=10, pady=(0, 6))

    def _build_transactions_tab(self):
        # --- entry form
        form = ttk.LabelFrame(self.tab_tx, text="Transaction")
        form.pack(fill="x", padx=6, pady=6)
        self.v_date = tk.StringVar(value=date.today().isoformat())
        self.v_kind = tk.StringVar(value="expense")
        self.v_cat = tk.StringVar()
        self.v_amount = tk.StringVar()
        self.v_desc = tk.StringVar()

        fields = [("Date (YYYY-MM-DD)", ttk.Entry(form, textvariable=self.v_date, width=14)),
                  ("Type", ttk.Combobox(form, textvariable=self.v_kind, width=10,
                                        values=("income", "expense"), state="readonly")),
                  ("Category", None),
                  ("Amount", ttk.Entry(form, textvariable=self.v_amount, width=12)),
                  ("Description", ttk.Entry(form, textvariable=self.v_desc, width=30))]
        self.cat_combo = ttk.Combobox(form, textvariable=self.v_cat, width=16)
        fields[2] = ("Category", self.cat_combo)
        for col, (label, widget) in enumerate(fields):
            ttk.Label(form, text=label).grid(row=0, column=col, sticky="w", padx=4)
            widget.grid(row=1, column=col, padx=4, pady=(0, 6), sticky="w")

        btns = ttk.Frame(form)
        btns.grid(row=2, column=0, columnspan=5, sticky="w", padx=4, pady=(0, 6))
        ttk.Button(btns, text="Add", command=self.add_tx).pack(side="left", padx=2)
        ttk.Button(btns, text="Update selected", command=self.update_tx).pack(side="left", padx=2)
        ttk.Button(btns, text="Delete selected", command=self.delete_tx).pack(side="left", padx=2)
        ttk.Button(btns, text="Clear form", command=self.clear_form).pack(side="left", padx=2)
        ttk.Button(btns, text="Export CSV", command=self.export_csv).pack(side="left", padx=12)

        # --- filters
        flt = ttk.LabelFrame(self.tab_tx, text="Search / filter")
        flt.pack(fill="x", padx=6)
        self.f_kw = tk.StringVar()
        self.f_kind = tk.StringVar(value="all")
        self.f_month = tk.StringVar()
        ttk.Label(flt, text="Keyword").pack(side="left", padx=(6, 2))
        ttk.Entry(flt, textvariable=self.f_kw, width=18).pack(side="left")
        ttk.Label(flt, text="Type").pack(side="left", padx=(10, 2))
        ttk.Combobox(flt, textvariable=self.f_kind, width=8, state="readonly",
                     values=("all", "income", "expense")).pack(side="left")
        ttk.Label(flt, text="Month (YYYY-MM)").pack(side="left", padx=(10, 2))
        ttk.Entry(flt, textvariable=self.f_month, width=10).pack(side="left")
        ttk.Button(flt, text="Apply", command=self.refresh_table).pack(side="left", padx=8, pady=4)
        ttk.Button(flt, text="Reset", command=self.reset_filters).pack(side="left")

        # --- table (click a heading to sort)
        cols = ("id", "date", "kind", "category", "amount", "description")
        self.tree = ttk.Treeview(self.tab_tx, columns=cols, show="headings", selectmode="browse")
        widths = {"id": 40, "date": 90, "kind": 70, "category": 120, "amount": 90, "description": 300}
        self.sort_col, self.sort_rev = "date", True
        for c in cols:
            self.tree.heading(c, text=c.title(), command=lambda c=c: self.sort_by(c))
            self.tree.column(c, width=widths[c], anchor="e" if c == "amount" else "w")
        self.tree.pack(fill="both", expand=True, padx=6, pady=6)
        self.tree.bind("<<TreeviewSelect>>", self.on_select)

    def _build_summary_tab(self):
        self.summary_text = tk.Text(self.tab_sum, font=("Courier", 11), state="disabled")
        self.summary_text.pack(fill="both", expand=True, padx=8, pady=8)

    def _build_budgets_tab(self):
        form = ttk.LabelFrame(self.tab_bud, text="Monthly category budget")
        form.pack(fill="x", padx=6, pady=6)
        self.b_cat = tk.StringVar()
        self.b_limit = tk.StringVar()
        self.b_month = tk.StringVar(value=date.today().isoformat()[:7])
        ttk.Label(form, text="Category").grid(row=0, column=0, padx=4, sticky="w")
        ttk.Entry(form, textvariable=self.b_cat, width=18).grid(row=1, column=0, padx=4, pady=4)
        ttk.Label(form, text="Monthly limit").grid(row=0, column=1, padx=4, sticky="w")
        ttk.Entry(form, textvariable=self.b_limit, width=12).grid(row=1, column=1, padx=4)
        ttk.Button(form, text="Set budget", command=self.set_budget).grid(row=1, column=2, padx=4)
        ttk.Button(form, text="Remove budget", command=self.remove_budget).grid(row=1, column=3, padx=4)
        ttk.Label(form, text="Show month (YYYY-MM)").grid(row=0, column=4, padx=(20, 4), sticky="w")
        ttk.Entry(form, textvariable=self.b_month, width=10).grid(row=1, column=4, padx=(20, 4))
        ttk.Button(form, text="Refresh", command=self.refresh_budgets).grid(row=1, column=5, padx=4)

        cols = ("category", "limit", "spent", "remaining", "percent")
        self.bud_tree = ttk.Treeview(self.tab_bud, columns=cols, show="headings")
        for c in cols:
            self.bud_tree.heading(c, text=c.title() if c != "percent" else "% used")
            self.bud_tree.column(c, width=120, anchor="w" if c == "category" else "e")
        self.bud_tree.tag_configure("over", foreground="#c0392b")
        self.bud_tree.pack(fill="both", expand=True, padx=6, pady=6)
        self.bud_tree.bind("<<TreeviewSelect>>", self.on_budget_select)

    # ------------------------------------------------------------- helpers
    def refresh_all(self):
        self.cat_combo["values"] = self.tracker.categories()
        self.refresh_table()
        self.refresh_summary()
        self.refresh_budgets()

    def refresh_table(self):
        self.tree.delete(*self.tree.get_children())
        kind = None if self.f_kind.get() == "all" else self.f_kind.get()
        try:
            rows = self.tracker.get_transactions(
                kind=kind, month=self.f_month.get().strip() or None,
                keyword=self.f_kw.get() or None,
                sort_by=self.sort_col, reverse=self.sort_rev)
        except ValueError as err:
            messagebox.showerror("Filter error", str(err))
            return
        for t in rows:
            self.tree.insert("", "end", iid=str(t.id),
                             values=(t.id, t.date.isoformat(), t.kind, t.category,
                                     f"{t.amount:,.2f}", t.description))
        self.status.set(f"{len(rows)} transaction(s) shown, {len(self.tracker.transactions)} total.")

    def refresh_summary(self):
        tot = self.tracker.totals()
        lines = [f"Income:  {tot['income']:>12,.2f}",
                 f"Expense: {tot['expense']:>12,.2f}",
                 f"Balance: {tot['balance']:>12,.2f}", "",
                 "Expenses by category", "-" * 30]
        lines += [f"{c:<16}{v:>12,.2f}" for c, v in self.tracker.category_totals().items()]
        lines += ["", "By month", "-" * 52]
        lines += [f"{m}  in {d['income']:>9,.2f}  out {d['expense']:>9,.2f}  net {d['net']:>9,.2f}"
                  for m, d in self.tracker.monthly_summary().items()]
        self.summary_text.config(state="normal")
        self.summary_text.delete("1.0", "end")
        self.summary_text.insert("1.0", "\n".join(lines))
        self.summary_text.config(state="disabled")

    def refresh_budgets(self):
        self.bud_tree.delete(*self.bud_tree.get_children())
        try:
            status = self.tracker.budget_status(self.b_month.get().strip())
        except ValueError:
            status = []
        for s in status:
            self.bud_tree.insert("", "end", iid=s["category"], tags=("over",) if s["over"] else (),
                                 values=(s["category"], f"{s['limit']:,.2f}", f"{s['spent']:,.2f}",
                                         f"{s['remaining']:,.2f}", f"{s['percent']}%"))

    def save_and_refresh(self):
        self.tracker.save()
        self.refresh_all()

    def sort_by(self, column):
        if column == "description":
            return  # not a sortable field in the core module
        self.sort_rev = not self.sort_rev if column == self.sort_col else False
        self.sort_col = column
        self.refresh_table()

    def reset_filters(self):
        self.f_kw.set("")
        self.f_kind.set("all")
        self.f_month.set("")
        self.refresh_table()

    def clear_form(self):
        self.selected_id = None
        self.v_date.set(date.today().isoformat())
        self.v_kind.set("expense")
        self.v_cat.set("")
        self.v_amount.set("")
        self.v_desc.set("")
        self.tree.selection_remove(self.tree.selection())

    def on_select(self, _event=None):
        sel = self.tree.selection()
        if not sel:
            return
        t = self.tracker.find(int(sel[0]))
        self.selected_id = t.id
        self.v_date.set(t.date.isoformat())
        self.v_kind.set(t.kind)
        self.v_cat.set(t.category)
        self.v_amount.set(f"{t.amount:.2f}")
        self.v_desc.set(t.description)

    def on_budget_select(self, _event=None):
        sel = self.bud_tree.selection()
        if sel:
            self.b_cat.set(sel[0])
            self.b_limit.set(f"{self.tracker.budgets[sel[0]]:.2f}")

    # ------------------------------------------------------------- actions
    def add_tx(self):
        try:
            self.tracker.add_transaction(self.v_date.get(), self.v_amount.get(), self.v_kind.get(),
                                         self.v_cat.get(), self.v_desc.get())
        except ValueError as err:
            messagebox.showerror("Cannot add", str(err))
            return
        self.save_and_refresh()
        self.clear_form()

    def update_tx(self):
        if self.selected_id is None:
            messagebox.showinfo("Update", "Select a transaction in the table first.")
            return
        try:
            self.tracker.update_transaction(
                self.selected_id, date=self.v_date.get(), amount=self.v_amount.get(),
                kind=self.v_kind.get(), category=self.v_cat.get(), description=self.v_desc.get())
        except ValueError as err:
            messagebox.showerror("Cannot update", str(err))
            return
        self.save_and_refresh()
        self.clear_form()

    def delete_tx(self):
        if self.selected_id is None:
            messagebox.showinfo("Delete", "Select a transaction in the table first.")
            return
        if messagebox.askyesno("Confirm delete", "Delete the selected transaction?"):
            self.tracker.delete_transaction(self.selected_id)
            self.save_and_refresh()
            self.clear_form()

    def set_budget(self):
        try:
            self.tracker.set_budget(self.b_cat.get(), self.b_limit.get())
        except ValueError as err:
            messagebox.showerror("Cannot set budget", str(err))
            return
        self.save_and_refresh()

    def remove_budget(self):
        try:
            self.tracker.remove_budget(self.b_cat.get())
        except (ValueError, KeyError) as err:
            messagebox.showerror("Cannot remove budget", str(err))
            return
        self.save_and_refresh()

    def export_csv(self):
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV files", "*.csv")])
        if path:
            try:
                n = self.tracker.export_csv(path)
                messagebox.showinfo("Export", f"Exported {n} transaction(s).")
            except OSError as err:
                messagebox.showerror("Export failed", str(err))

    def on_close(self):
        self.tracker.save()
        self.destroy()


if __name__ == "__main__":
    BudgetApp().mainloop()
