"""Release 2 · data quality: load a transactions CSV with pandas and split valid from invalid rows.

The original file is only read, never modified. Invalid rows are reported with
their row number and every reason; they are never corrected or deleted.
"""
from pathlib import Path

import pandas as pd

from .models import CATEGORIES, FIELDS, KINDS


class DataError(Exception):
    """The file cannot be analysed at all: missing file, missing columns or no rows."""


def load_csv(path) -> pd.DataFrame:
    """Read the CSV as text (no automatic conversions) and add a 'row' column.

    'row' is the line number as seen in a spreadsheet: the header is row 1,
    so the first transaction is row 2.
    """
    path = Path(path)
    if not path.exists():
        raise DataError(f"File not found: {path}. Check the path and try again.")
    try:
        # dtype=str + keep_default_na=False: every cell stays exactly as written,
        # and an empty cell is "" instead of being turned into NaN.
        df = pd.read_csv(path, dtype=str, keep_default_na=False)
    except pd.errors.EmptyDataError:
        raise DataError(f"{path} is empty. Expected a header: {','.join(FIELDS)}") from None

    missing = [col for col in FIELDS if col not in df.columns]
    if missing:
        raise DataError(
            f"{path} is missing column(s): {', '.join(missing)}. "
            f"Required columns: {', '.join(FIELDS)}."
        )
    if df.empty:
        raise DataError(f"{path} has a header but no transactions.")

    df = df[list(FIELDS)].copy()
    df.insert(0, "row", df.index + 2)
    return df


def _rule(mask: pd.Series, message: str, values: pd.Series) -> pd.Series:
    """Message (with the offending value) where mask is True, '' elsewhere."""
    return (message + " (got '" + values + "')").where(mask, "")


def validate(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return (valid, invalid).

    valid:   typed columns (date as datetime, amount as float) plus a derived 'month'.
    invalid: the original text of each bad row plus a 'reason' column.
    """
    dates = pd.to_datetime(df["date"], format="%Y-%m-%d", errors="coerce")
    amounts = pd.to_numeric(df["amount"], errors="coerce")

    bad_id = df["id"].str.strip() == ""
    bad_date = ~df["date"].str.fullmatch(r"\d{4}-\d{2}-\d{2}") | dates.isna()
    bad_kind = ~df["kind"].isin(KINDS)
    bad_category = ~df["category"].isin(CATEGORIES)
    bad_amount = amounts.isna() | (amounts <= 0) | (amounts == float("inf"))
    bad_currency = ~df["currency"].str.fullmatch(r"[A-Z]{3}")

    # Duplicate ids: the first occurrence is kept, every later one is invalid.
    first_row = df.drop_duplicates("id").set_index("id")["row"]
    duplicate = df["id"].duplicated(keep="first") & ~bad_id
    duplicate_msg = (
        "duplicate id, first used in row " + df["id"].map(first_row).astype(str)
    ).where(duplicate, "")

    messages = pd.concat(
        [
            _rule(bad_id, "id is missing", df["id"]),
            duplicate_msg,
            _rule(bad_date, "date must be a real date in YYYY-MM-DD format", df["date"]),
            _rule(bad_kind, "kind must be expense or income", df["kind"]),
            _rule(bad_category, "category must be one of " + "/".join(CATEGORIES), df["category"]),
            _rule(bad_amount, "amount must be a finite number > 0", df["amount"]),
            _rule(bad_currency, "currency must be a 3-letter uppercase ISO code", df["currency"]),
        ],
        axis=1,
    )
    reason = messages.apply(lambda parts: "; ".join(p for p in parts if p), axis=1)
    is_valid = reason == ""

    valid = df[is_valid].copy()
    valid["date"] = dates[is_valid]
    valid["amount"] = amounts[is_valid]
    valid["month"] = valid["date"].dt.strftime("%Y-%m")  # derived column used for grouping

    invalid = df[~is_valid].copy()
    invalid["reason"] = reason[~is_valid]
    return valid, invalid