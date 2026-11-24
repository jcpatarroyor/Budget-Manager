# Budget Manager · Release 1

Interactive command-line budget manager. It records income and expenses, saves them to a CSV file, validates every input at the boundary, and reports totals by category.

## Setup
Requires uv (https://docs.astral.sh/uv/).

    uv sync

## Run
    uv run budget-manager                                # your data: data/transactions.csv
    uv run budget-manager data/sample_transactions.csv   # sample data (4 valid, 6 invalid rows)

Menu: 1) Add transaction · 2) List transactions · 3) Report · 4) Quit

## Example
    Choose: 1
    Date (YYYY-MM-DD): 2026-11-24
    Kind (expense/income): expense
    Category (food, transport, housing, leisure, health, salary, other): food
    Amount: 12.50
    Currency [EUR]:
    Saved T001

Loading the sample file reports each invalid row with its row number, e.g. `Row 5: amount must be > 0.`

## Test
    uv run pytest

10 tests: a normal add-and-report case, boundaries (amount 0 and -5 rejected, 0.01 accepted, empty list, impossible date 2026-09-31), invalid input (unknown category, malformed CSV rows, duplicate ids) and a save → load round trip.

## Project structure
    src/budget_manager/
      models.py      Transaction schema (frozen dataclass)
      validation.py  boundary checks with actionable error messages
      services.py    business logic: add, filter, summarize
      storage.py     CSV load/save (atomic write)
      cli.py         menu, prompts and printing only

## Known limitations
- Reports add amounts in different currencies together (no conversion).
- Transactions can't be edited or deleted yet.
- Categories are a fixed list defined in models.py.
- If the project folder is synced by iCloud (e.g. Desktop) on macOS with Python 3.14, keep the virtual environment in a `.venv.nosync` folder: iCloud marks files as hidden and Python then skips them.