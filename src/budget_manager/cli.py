"""Command-line interface: prompts and printing only. All logic lives in services."""
import sys

from .services import add_transaction, filter_transactions, summarize
from .storage import load_transactions, save_transactions
from .validation import ValidationError

DEFAULT_FILE = "data/transactions.csv"
MENU = """
1) Add transaction
2) List transactions
3) Report
4) Quit"""


def ask_transaction() -> dict:
    """Ask the user for each field and return the raw answers (not validated yet)."""
    return {
        "date": input("Date (YYYY-MM-DD): "),
        "kind": input("Kind (expense/income): "),
        "category": input("Category: "),
        "amount": input("Amount: "),
        "currency": input("Currency [EUR]: ") or "EUR",
    }


def print_transactions(transactions) -> None:
    if not transactions:
        print("No transactions.")
        return
    for t in transactions:
        print(f"{t.id}  {t.date}  {t.kind:<7}  {t.category:<10}  {t.amount:>10.2f} {t.currency}")


def print_report(summary: dict) -> None:
    print(f"Income:   {summary['income']:>10.2f}")
    print(f"Expenses: {summary['expenses']:>10.2f}")
    print(f"Balance:  {summary['balance']:>10.2f}")
    for category, total in sorted(summary["by_category"].items()):
        print(f"  {category:<10} {total:>10.2f}")


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    path = args[0] if args else DEFAULT_FILE
    transactions, errors = load_transactions(path)
    for e in errors:
        print("Skipped:", e)
    print(f"Loaded {len(transactions)} transactions from {path}.")
    while True:
        print(MENU)
        choice = input("Choose: ").strip()
        if choice == "1":
            try:
                transactions = add_transaction(transactions, ask_transaction())
            except ValidationError as err:
                print("Not saved:", err)
                continue
            save_transactions(path, transactions)
            print("Saved", transactions[-1].id)
        elif choice == "2":
            kind = input("Filter by kind (blank = all): ").strip() or None
            print_transactions(filter_transactions(transactions, kind=kind))
        elif choice == "3":
            month = input("Month YYYY-MM (blank = all): ").strip() or None
            print_report(summarize(filter_transactions(transactions, month=month)))
        elif choice == "4":
            print("Bye!")
            return 0
        else:
            print("Please choose 1, 2, 3 or 4.")


if __name__ == "__main__":
    sys.exit(main())