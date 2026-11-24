"""Boundary checks: turn raw text into a valid Transaction or raise a clear error."""
from datetime import date

from .models import CATEGORIES, FIELDS, KINDS, Transaction


class ValidationError(ValueError):
    """Raised when input breaks a rule. The message says what to fix."""


def parse_transaction(raw: dict, where: str = "") -> Transaction:
    """Validate a dict of raw values (from the user or a CSV row) and build a Transaction.

    `where` is put in front of every error message, e.g. "Row 4".
    """
    prefix = f"{where}: " if where else ""

    missing = [f for f in FIELDS if not str(raw.get(f, "")).strip()]
    if missing:
        raise ValidationError(f"{prefix}missing {', '.join(missing)}.")

    tx_id = str(raw["id"]).strip()

    date_text = str(raw["date"]).strip()
    try:
        date.fromisoformat(date_text)
    except ValueError:
        raise ValidationError(f"{prefix}date must be YYYY-MM-DD, got {date_text!r}.") from None

    kind = str(raw["kind"]).strip().lower()
    if kind not in KINDS:
        raise ValidationError(f"{prefix}kind must be expense or income, got {kind!r}.")

    category = str(raw["category"]).strip().lower()
    if category not in CATEGORIES:   # policy: reject unknown categories, never guess
        raise ValidationError(f"{prefix}unknown category {category!r}. Allowed: {', '.join(CATEGORIES)}.")

    try:
        amount = float(str(raw["amount"]).strip())
    except ValueError:
        raise ValidationError(f"{prefix}amount must be a number, got {raw['amount']!r}.") from None
    if amount <= 0:
        raise ValidationError(f"{prefix}amount must be > 0.")

    currency = str(raw["currency"]).strip().upper()
    if len(currency) != 3 or not currency.isalpha():
        raise ValidationError(f"{prefix}currency must be a 3-letter ISO code, got {currency!r}.")

    return Transaction(tx_id, date_text, kind, category, round(amount, 2), currency)