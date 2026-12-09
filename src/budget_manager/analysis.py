"""Release 2 · pandas analysis of VALID transactions (output of quality.validate).

Every monetary total and percentage is calculated per currency:
amounts in different currencies are never added together.
"""
import re
from pathlib import Path

import pandas as pd

from .models import CATEGORIES

MONEY = ["income", "expenses", "balance"]


def filter_transactions(df: pd.DataFrame, month: str | None = None,
                        category: str | None = None) -> pd.DataFrame:
    """Keep only rows of the given year-month (YYYY-MM) and/or category."""
    if month is not None:
        if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", month):
            raise ValueError(f"month must be YYYY-MM, e.g. 2026-10 (got '{month}')")
        df = df[df["month"] == month]
    if category is not None:
        if category not in CATEGORIES:
            raise ValueError(f"category must be one of {', '.join(CATEGORIES)} (got '{category}')")
        df = df[df["category"] == category]
    return df


def _income_expenses(df: pd.DataFrame, by: list[str]) -> pd.DataFrame:
    """Total income, expenses and balance for each group in `by`."""
    totals = (
        df.groupby(by + ["kind"])["amount"].sum()
        .unstack("kind", fill_value=0.0)            # one column per kind
        .reindex(columns=["income", "expense"], fill_value=0.0)
        .rename(columns={"expense": "expenses"})
    )
    totals["balance"] = totals["income"] - totals["expenses"]
    return totals[MONEY].round(2).reset_index()


def overview(df: pd.DataFrame) -> pd.DataFrame:
    """Per currency: number of transactions, total income, total expenses, balance."""
    if df.empty:
        return pd.DataFrame(columns=["currency", "transactions", *MONEY])
    counts = df.groupby("currency").size().rename("transactions").reset_index()
    return counts.merge(_income_expenses(df, ["currency"]), on="currency")


def monthly_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Per currency and year-month: income, expenses and balance."""
    if df.empty:
        return pd.DataFrame(columns=["currency", "month", *MONEY])
    return _income_expenses(df, ["currency", "month"]).sort_values(["currency", "month"],
                                                                   ignore_index=True)


def category_ranking(df: pd.DataFrame) -> pd.DataFrame:
    """Spending per category, highest first, with each category's share of expenses.

    Denominator of share_pct: total expenses of the SAME currency (in the data given).
    A currency with transactions but zero expenses gets one row with share_pct 'N/A'.
    """
    columns = ["currency", "rank", "category", "expenses", "total_expenses", "share_pct"]
    expenses = df[df["kind"] == "expense"]
    ranking = (
        expenses.groupby(["currency", "category"], as_index=False)["amount"].sum()
        .rename(columns={"amount": "expenses"})
        .sort_values(["currency", "expenses"], ascending=[True, False], ignore_index=True)
    )
    ranking["rank"] = ranking.groupby("currency").cumcount() + 1
    ranking["total_expenses"] = ranking.groupby("currency")["expenses"].transform("sum")
    ranking["share_pct"] = (ranking["expenses"] / ranking["total_expenses"] * 100).round(2)

    no_expenses = sorted(set(df["currency"]) - set(ranking["currency"]))
    if no_expenses:
        empty_rows = pd.DataFrame({"currency": no_expenses, "rank": 0, "category": "(none)",
                                   "expenses": 0.0, "total_expenses": 0.0, "share_pct": "N/A"})
        ranking = pd.concat([ranking.astype({"share_pct": object}), empty_rows],
                            ignore_index=True)

    ranking[["expenses", "total_expenses"]] = ranking[["expenses", "total_expenses"]].round(2)
    return ranking.reindex(columns=columns)


def export_reports(df: pd.DataFrame, invalid: pd.DataFrame, out_dir, source) -> list[Path]:
    """Write monthly_summary.csv, category_ranking.csv and invalid_rows.csv to out_dir.

    Refuses to write over the original transaction file.
    """
    out_dir = Path(out_dir)
    reports = {
        out_dir / "monthly_summary.csv": monthly_summary(df),
        out_dir / "category_ranking.csv": category_ranking(df),
        out_dir / "invalid_rows.csv": invalid,
    }
    source = Path(source).resolve()
    for path in reports:
        if path.resolve() == source:
            raise ValueError(f"Refusing to overwrite the original file {source}")

    out_dir.mkdir(parents=True, exist_ok=True)
    for path, table in reports.items():
        table.to_csv(path, index=False, float_format="%.2f")
    return list(reports)