 Personal Expense Tracker

A Python application for recording income and expenses, with two interfaces: a command-line version and a graphical version. Both use the same core logic and share one data file.

## Features

- Add, view, search, edit and delete income and expense transactions
- Each transaction has a date, type (income or expense), category, amount and description
- Summary of totals, categories and months
- Set and remove category budgets, and check budget status for a month
- Export transactions to CSV
- Data saved to `budget_data.json`, shared by both versions, so a record added in one appears in the other
