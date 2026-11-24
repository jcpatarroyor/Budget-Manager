"""Run with:  uv run pytest"""
import pytest

from budget_manager.services import add_transaction, summarize
from budget_manager.storage import load_transactions, save_transactions
from budget_manager.validation import ValidationError, parse_transaction

GOOD = {"date": "2026-09-04", "kind": "expense", "category": "food", "amount": "18.50", "currency": "EUR"}


def test_add_and_summarize_normal_case():
    txs = add_transaction([], {**GOOD, "kind": "income", "category": "salary", "amount": "1000"})
    txs = add_transaction(txs, GOOD)
    assert [t.id for t in txs] == ["T001", "T002"]
    assert summarize(txs) == {"income": 1000.0, "expenses": 18.5, "balance": 981.5, "by_category": {"food": 18.5}}


@pytest.mark.parametrize("amount", ["0", "-5"])
def test_amount_must_be_positive(amount):
    with pytest.raises(ValidationError, match="amount must be > 0"):
        parse_transaction({**GOOD, "id": "T1", "amount": amount})


def test_smallest_positive_amount_is_accepted():
    assert parse_transaction({**GOOD, "id": "T1", "amount": "0.01"}).amount == 0.01


def test_unknown_category_is_rejected():
    with pytest.raises(ValidationError, match="unknown category 'crypto'"):
        parse_transaction({**GOOD, "id": "T1", "category": "crypto"})


def test_invalid_date_is_rejected():
    with pytest.raises(ValidationError, match="date must be YYYY-MM-DD"):
        parse_transaction({**GOOD, "id": "T1", "date": "2026-09-31"})


def test_empty_list_summary():
    assert summarize([]) == {"income": 0, "expenses": 0, "balance": 0, "by_category": {}}


def test_save_then_load_round_trip(tmp_path):
    path = tmp_path / "tx.csv"
    txs = add_transaction(add_transaction([], GOOD), {**GOOD, "amount": "2.25"})
    save_transactions(path, txs)
    loaded, errors = load_transactions(path)
    assert loaded == txs and errors == []


def test_bad_rows_are_reported_with_row_numbers():
    loaded, errors = load_transactions("data/sample_transactions.csv")
    assert [t.id for t in loaded] == ["T001", "T002", "T003", "T009"]
    assert "Row 5: amount must be > 0." in errors
    assert len(errors) == 6


def test_missing_file_means_empty(tmp_path):
    assert load_transactions(tmp_path / "nope.csv") == ([], [])