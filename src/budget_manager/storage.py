"""Persistence: read and write transactions as CSV. No business rules here."""
import csv
import os
from pathlib import Path

from .models import FIELDS, Transaction
from .validation import ValidationError, parse_transaction


def load_transactions(path: str | Path) -> tuple[list[Transaction], list[str]]:
    """Read a CSV file. Return (valid transactions, error messages for bad rows).

    A missing file means "no transactions yet", not an error.
    """
    path = Path(path)
    if not path.exists():
        return [], []
    transactions, errors, seen = [], [], set()
    with open(path, newline="", encoding="utf-8") as f:
        for row_number, row in enumerate(csv.DictReader(f), start=2):  # row 1 is the header
            try:
                tx = parse_transaction(row, where=f"Row {row_number}")
                if tx.id in seen:
                    raise ValidationError(f"Row {row_number}: duplicate id {tx.id}.")
            except ValidationError as err:
                errors.append(str(err))
                continue
            seen.add(tx.id)
            transactions.append(tx)
    return transactions, errors


def save_transactions(path: str | Path, transactions: list[Transaction]) -> None:
    """Write all transactions safely: write a temporary file, then replace the real one."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        for t in transactions:
            writer.writerow(t.to_row())
    os.replace(tmp, path)   # atomic: the file is either the old version or the new one