"""Release 2 · terminal commands for the pandas analysis (argparse).

    budget-analysis validate FILE
    budget-analysis analyze  FILE [--month YYYY-MM] [--category NAME]
    budget-analysis export   FILE [--month YYYY-MM] [--category NAME] [--out DIR]

This module only parses arguments and prints; the work is done in quality.py and analysis.py.
"""
import argparse
import sys

import pandas as pd

from .analysis import category_ranking, export_reports, filter_transactions, monthly_summary, overview
from .quality import DataError, load_csv, validate


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="budget-analysis",
                                     description="Analyse a transactions CSV with pandas.")
    commands = parser.add_subparsers(dest="command", required=True)

    commands.add_parser("validate", help="report invalid and duplicate rows").add_argument("file")

    for name, text in [("analyze", "print overview, monthly summary and category ranking"),
                       ("export", "write the reports as CSV files")]:
        cmd = commands.add_parser(name, help=text)
        cmd.add_argument("file", help="transactions CSV (id,date,kind,category,amount,currency)")
        cmd.add_argument("--month", help="only this year-month, e.g. 2026-10")
        cmd.add_argument("--category", help="only this category, e.g. food")
        if name == "export":
            cmd.add_argument("--out", default="reports", help="output folder (default: reports)")
    return parser


def print_table(title: str, table: pd.DataFrame) -> None:
    print(f"\n== {title} ==")
    print("(no rows)" if table.empty else table.to_string(index=False, float_format="%.2f"))


def print_quality(valid: pd.DataFrame, invalid: pd.DataFrame) -> None:
    print(f"{len(valid)} valid, {len(invalid)} invalid rows (invalid rows are excluded, "
          "the file is not modified).")
    for _, bad in invalid.iterrows():
        print(f"  Row {bad['row']} (id '{bad['id']}'): {bad['reason']}")


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        valid, invalid = validate(load_csv(args.file))
        print_quality(valid, invalid)
        if args.command == "validate":
            return 0

        selected = filter_transactions(valid, month=args.month, category=args.category)
        if selected.empty:
            print("No valid transactions match this selection.")
            return 0
        if args.month or args.category:
            print(f"Filter: month={args.month or 'all'}, category={args.category or 'all'}")

        if args.command == "analyze":
            print_table("Overview (per currency)", overview(selected))
            print_table("Monthly summary", monthly_summary(selected))
            print_table("Expense ranking (share_pct = category / total expenses of that currency)",
                        category_ranking(selected))
        else:
            for path in export_reports(selected, invalid, args.out, source=args.file):
                print("Wrote", path)
        return 0
    except (DataError, ValueError) as err:
        print("Error:", err, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())