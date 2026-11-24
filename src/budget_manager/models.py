"""Transaction schema: the contract every other module relies on."""
from dataclasses import dataclass

KINDS = ("expense", "income")
CATEGORIES = ("food", "transport", "housing", "leisure", "health", "salary", "other")
FIELDS = ("id", "date", "kind", "category", "amount", "currency")


@dataclass(frozen=True)
class Transaction:
    """One validated money movement. Frozen: it cannot change after creation."""

    id: str
    date: str        # ISO format, e.g. "2026-09-04"
    kind: str        # "expense" or "income"
    category: str    # one of CATEGORIES
    amount: float    # always positive
    currency: str    # ISO code, e.g. "EUR"

    def to_row(self) -> dict:
        """Return the transaction as a dict of strings, ready for a CSV file."""
        return {
            "id": self.id,
            "date": self.date,
            "kind": self.kind,
            "category": self.category,
            "amount": f"{self.amount:.2f}",
            "currency": self.currency,
        }