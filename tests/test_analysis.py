"""Release 2 tests: pandas validation, analysis and export."""
from pathlib import Path

import pandas as pd
import pytest

from budget_manager.analysis import (category_ranking, export_reports, filter_transactions,
                                     monthly_summary, overview)
from budget_manager.quality import DataError, load_csv, validate

DATA = Path(__file__).parent.parent / "data"
HEADER = "id,date,kind,category,amount,currency\n"


def write_csv(tmp_path, rows: str) -> Path:
    path = tmp_path / "tx.csv"
    path.write_text(HEADER + rows)
    return path


def load_valid(path):
    valid, _ = validate(load_csv(path))
    return valid


# 1. Normal summary -----------------------------------------------------------
def test_overview_of_sample_file():
    table = overview(load_valid(DATA / "transactions_2026.csv")).set_index("currency")
    assert table.loc["EUR"].to_dict() == {"transactions": 21, "income": 7650.00,
                                          "expenses": 3440.00, "balance": 4210.00}


def test_monthly_summary_of_sample_file():
    table = monthly_summary(load_valid(DATA / "transactions_2026.csv"))
    october = table[(table["currency"] == "EUR") & (table["month"] == "2026-10")].iloc[0]
    assert (october["income"], october["expenses"], october["balance"]) == (2650.00, 1211.65, 1438.35)
    assert list(table["month"]) == ["2026-09", "2026-10", "2026-11", "2026-11"]


def test_currencies_are_never_added_together(tmp_path):
    path = write_csv(tmp_path, "A1,2026-10-01,expense,food,10.00,EUR\n"
                               "A2,2026-10-02,expense,food,30.00,USD\n")
    ranking = category_ranking(load_valid(path)).set_index("currency")
    assert ranking.loc["EUR", "expenses"] == 10.00
    assert ranking.loc["USD", "expenses"] == 30.00
    assert ranking.loc["EUR", "share_pct"] == 100.00    # denominator = EUR expenses only


# 2. Filter --------------------------------------------------------------------
def test_filter_by_month_and_category():
    selected = filter_transactions(load_valid(DATA / "transactions_2026.csv"),
                                   month="2026-10", category="food")
    assert list(selected["id"]) == ["T010", "T013"]
    assert round(selected["amount"].sum(), 2) == 142.05


def test_filter_rejects_bad_month():
    with pytest.raises(ValueError, match="month must be YYYY-MM"):
        filter_transactions(load_valid(DATA / "transactions_2026.csv"), month="2026-13")


# 3. Boundary cases ------------------------------------------------------------
def test_share_is_na_when_total_expenses_are_zero(tmp_path):
    path = write_csv(tmp_path, "S1,2026-10-01,income,salary,2500.00,EUR\n")
    ranking = category_ranking(load_valid(path))
    assert ranking.loc[0, "share_pct"] == "N/A"
    assert ranking.loc[0, "total_expenses"] == 0.0


def test_smallest_positive_amount_is_valid_and_zero_is_not(tmp_path):
    path = write_csv(tmp_path, "B1,2026-10-01,expense,food,0.01,EUR\n"
                               "B2,2026-10-01,expense,food,0,EUR\n")
    valid, invalid = validate(load_csv(path))
    assert list(valid["id"]) == ["B1"]
    assert list(invalid["id"]) == ["B2"]


# 4. Invalid data --------------------------------------------------------------
def test_invalid_sample_reports_each_problem():
    valid, invalid = validate(load_csv(DATA / "invalid_transactions.csv"))
    assert list(valid["id"]) == ["T101", "T102", "T113"]      # first T102 is kept
    assert len(invalid) == 12
    reasons = dict(zip(invalid["row"], invalid["reason"]))
    assert reasons[4] == "duplicate id, first used in row 3"
    assert reasons[5].startswith("date must be a real date")   # 2026-02-30
    assert reasons[7] == "amount must be a finite number > 0 (got 'abc')"
    assert reasons[10] == "amount must be a finite number > 0 (got 'inf')"


def test_original_file_is_not_modified():
    path = DATA / "invalid_transactions.csv"
    before = path.read_bytes()
    validate(load_csv(path))
    assert path.read_bytes() == before


@pytest.mark.parametrize("content, message", [
    (None, "File not found"),
    ("", "is empty"),
    (HEADER, "has a header but no transactions"),
    ("id,date,kind\nX1,2026-10-01,income\n", "missing column"),
])
def test_unusable_files_give_clear_errors(tmp_path, content, message):
    path = tmp_path / "bad.csv"
    if content is not None:
        path.write_text(content)
    with pytest.raises(DataError, match=message):
        load_csv(path)


# 5. Export and read back -------------------------------------------------------
def test_export_and_read_back(tmp_path):
    source = DATA / "transactions_2026.csv"
    before = source.read_bytes()
    valid, invalid = validate(load_csv(source))
    export_reports(valid, invalid, tmp_path, source=source)

    monthly = pd.read_csv(tmp_path / "monthly_summary.csv")
    assert list(monthly.columns) == ["currency", "month", "income", "expenses", "balance"]
    assert monthly.iloc[0].to_dict() == {"currency": "EUR", "month": "2026-09", "income": 2500.0,
                                         "expenses": 1102.05, "balance": 1397.95}
    ranking = pd.read_csv(tmp_path / "category_ranking.csv")
    assert ranking.iloc[0]["category"] == "housing"
    assert ranking.iloc[0]["share_pct"] == 74.13
    assert source.read_bytes() == before                    # original untouched


def test_export_refuses_to_overwrite_the_source(tmp_path):
    source = tmp_path / "monthly_summary.csv"
    source.write_text(HEADER + "A1,2026-10-01,expense,food,10.00,EUR\n")
    valid, invalid = validate(load_csv(source))
    with pytest.raises(ValueError, match="Refusing to overwrite"):
        export_reports(valid, invalid, tmp_path, source=source)