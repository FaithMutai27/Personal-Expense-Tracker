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

## Project structure

| File | Purpose |
|---|---|
| `budget_core.py` | Core logic: loading, storing, adding, editing, deleting, calculating and filtering transactions |
| `budget_cli.py` | Command-line interface |
| `budget_gui.py` | Graphical interface (Tkinter) |
| `test_budget_core.py` | Unit tests for the core logic |
| `budget_data.json` | Sample transaction data shared by both versions |
| `utilities.csv` | Sample CSV export of the transactions |
| `requirements.txt` | Python version and dependency notes |

## Running the tests

```
python3 -m unittest -v
```

## Development notes

This repository was created after the initial prototype was completed. The files were then added to Git in logical stages. Tasks were tracked as GitHub issues, and the GUI version was developed on a `feature/gui-version` branch and merged through a pull request.

## GenAI acknowledgement

Generative AI (Claude, by Anthropic) was used in this project as follows:

- **Git and GitHub work (Assessment 2):** Claude provided guidance on setting up the repository, creating issues, committing, using a feature branch and pull request, and creating a release. It also helped draft and structure this README.
- **Python code (Assessment 1):** Claude was used only to review the code and tests. The application code was written by me.
