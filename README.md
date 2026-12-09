# Budget Manager · Release 2 (pandas)

Command-line budget manager. Release 1 records income and expenses through an interactive menu and saves them to CSV. Release 2 adds a pandas analysis: it checks data quality, calculates summaries per currency and exports reports as CSV.

## Setup
Requires uv (https://docs.astral.sh/uv/).

    uv sync

## Commands (Release 2 · analysis)

Analyse a supplied file:

    uv run budget-analysis analyze data/transactions_2026.csv

Filter transactions by year-month and/or category:

    uv run budget-analysis analyze data/transactions_2026.csv --month 2026-10 --category food
    uv run budget-analysis analyze data/transactions_2026.csv --category housing

Check data quality only (invalid and duplicate rows):

    uv run budget-analysis validate data/invalid_transactions.csv

Export the reports (default folder `reports/`, never the original file):

    uv run budget-analysis export data/transactions_2026.csv
    uv run budget-analysis export data/transactions_2026.csv --month 2026-11 --out reports/november

Exported files: `monthly_summary.csv` (currency, month, income, expenses, balance), `category_ranking.csv` (currency, rank, category, expenses, total_expenses, share_pct) and `invalid_rows.csv` (original row + reason). Example exports are in `reports/`.

## Interactive menu (Release 1)

    uv run budget-manager data/transactions.csv

Menu: 1) Add transaction · 2) List transactions · 3) Report · 4) Quit

## Examples

Filter October food expenses:

    $ uv run budget-analysis analyze data/transactions_2026.csv --month 2026-10 --category food
    24 valid, 0 invalid rows (invalid rows are excluded, the file is not modified).
    Filter: month=2026-10, category=food

    == Overview (per currency) ==
    currency  transactions  income  expenses  balance
         EUR             2    0.00    142.05  -142.05

Invalid data is reported, never corrected or deleted:

    $ uv run budget-analysis validate data/invalid_transactions.csv
    3 valid, 12 invalid rows (invalid rows are excluded, the file is not modified).
      Row 4 (id 'T102'): duplicate id, first used in row 3
      Row 5 (id 'T103'): date must be a real date in YYYY-MM-DD format (got '2026-02-30')
      Row 7 (id 'T105'): amount must be a finite number > 0 (got 'abc')
      ...

A missing file, an empty file, a header without rows or missing columns stop with a clear `Error:` message (exit code 1).

## Data rules
- Required columns: id, date, kind, category, amount, currency (missing ones are listed by name).
- id: not empty and unique. Duplicates: the first occurrence is kept, later ones are reported as invalid with the row of the first one.
- date: a real calendar date in YYYY-MM-DD.
- kind: expense or income. category: food, transport, housing, leisure, health, salary, other.
- amount: a finite number > 0 (0, negatives, text, empty and inf are invalid).
- currency: 3 uppercase letters (e.g. EUR). "eur" is rejected, not converted.
- Every total and percentage is calculated separately for each currency.
- share_pct = category expenses / total expenses of the same currency (after filters) × 100. If that total is 0, share_pct is N/A.

## Sample data
- `data/transactions_2026.csv`: 24 valid transactions, Sep–Nov 2026, income and expenses, 6 categories, EUR and USD.
- `data/invalid_transactions.csv`: 15 rows, 3 valid and 12 invalid (duplicate id, impossible and wrongly formatted dates, text / negative / zero / inf / empty amounts, unknown category and kind, lowercase currency, missing id).
- `data/sample_transactions.csv`: Release 1 sample (mixed valid and invalid rows).

## Tests

    uv run pytest -v

25 tests. `tests/test_analysis.py` (Release 2) covers a normal summary (overview and monthly totals of the sample file), filters (month + category, invalid month), boundary cases (0.01 valid vs 0 invalid, N/A when expenses are 0), invalid data (each error in the invalid sample, missing/empty files, missing columns, original file unchanged), currency separation and an export → read-back check. `tests/test_budget.py` keeps the Release 1 tests.

## Project structure
    src/budget_manager/
      models.py       transaction schema and allowed values
      validation.py   Release 1 boundary checks (one transaction)
      services.py     Release 1 business logic
      storage.py      Release 1 CSV load/save
      cli.py          Release 1 interactive menu
      quality.py      Release 2 load CSV with pandas, schema checks, valid/invalid split
      analysis.py     Release 2 overview, monthly summary, ranking, filter, export
      report_cli.py   Release 2 terminal commands (argparse)

## Interpretation (sample data, EUR)
1. Housing dominates spending: 2,550.00 of 3,440.00 EUR, i.e. 74.13% of all EUR expenses. Food is a distant second with 9.94%.
2. The household saves more than half of its income: balance 4,210.00 / income 7,650.00 = 55.0% over three months. October had the highest expenses (1,211.65 EUR) because of extra leisure (120.00) and an "other" expense (45.00).

Limitation: the data is a small invented sample (24 transactions, 3 months), so it shows how the analysis works but not real spending habits. The 3 USD transactions cannot be compared with EUR because there is no currency conversion.

## Known limitations
- No currency conversion: totals are shown per currency and never combined.
- For duplicate ids the first occurrence is kept, even if the later one was the correct record.
- Categories are a fixed list in models.py.
- The filter accepts one month and/or one category at a time.
- Exporting again to the same folder replaces the previous reports.
- On macOS with iCloud Desktop sync and Python 3.14, keep the virtual environment in `.venv.nosync` (iCloud marks files as hidden and Python skips them).

## Assessed version
Commit: COMMIT_ID