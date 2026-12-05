 Personal Expense Tracker

A Python application for recording income and expenses, with two interfaces: a command-line version and a graphical version. Both use the same core logic and share one data file.

## Features

- Add, view, search, edit and delete income and expense transactions
- Each transaction has a date, type (income or expense), category, amount and description
- Summary of totals, categories and months
- Set and remove category budgets, and check budget status for a month
- Export transactions to CSV
- Data saved to `budget_data.json`, shared by both versions, so a record added in one appears in the other
  
## Requirements

- Python 3.9 or higher
- No third-party packages are needed. The GUI uses Tkinter, which is included with Python.

```
pip3 install -r requirements.txt
```

## How to run

Open a terminal in the project folder, then run one of:

```
python3 budget_cli.py   # command-line version
python3 budget_gui.py   # graphical version
```

On Windows, use `python` instead of `python3`.
