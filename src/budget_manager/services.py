"""Business logic: add, filter and summarise. No input(), no print(), no files."""
from .models import Transaction
from .validation import ValidationError, parse_transaction


def next_id(transactions: list[Transaction]) -> str:
    """Return the next free id: T001, T002, ..."""
    numbers = [int(t.id[1:]) for t in transactions if t.id[1:].isdigit()]
    return f"T{max(numbers, default=0) + 1:03d}"


def add_transaction(transactions: list[Transaction], raw: dict) -> list[Transaction]:
    """Validate raw data and return a NEW list with the transaction added."""
    raw = dict(raw)
    if not str(raw.get("id", "")).strip():
        raw["id"] = next_id(transactions)
    tx = parse_transaction(raw)
    if any(t.id == tx.id for t in transactions):
        raise ValidationError(f"id {tx.id} already exists.")
    return transactions + [tx]


def filter_transactions(transactions: list[Transaction], kind: str | None = None,
                        category: str | None = None, month: str | None = None) -> list[Transaction]:
    """Return the transactions that match every filter given. month is 'YYYY-MM'."""
    return [
        t for t in transactions
        if (kind is None or t.kind == kind)
        and (category is None or t.category == category)
        and (month is None or t.date.startswith(month))
    ]


def summarize(transactions: list[Transaction]) -> dict:
    """Return income, expenses, balance and expenses per category."""
    income = sum(t.amount for t in transactions if t.kind == "income")
    expenses = sum(t.amount for t in transactions if t.kind == "expense")
    by_category: dict[str, float] = {}
    for t in transactions:
        if t.kind == "expense":
            by_category[t.category] = round(by_category.get(t.category, 0) + t.amount, 2)
    return {
        "income": round(income, 2),
        "expenses": round(expenses, 2),
        "balance": round(income - expenses, 2),
        "by_category": by_category,
    }