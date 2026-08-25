"""Application entry point and command-line interface."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from invoice import Invoice, parse_decimal, parse_item


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Create a simple invoice.")
    parser.add_argument("--customer", default="Walk-in customer")
    parser.add_argument("--item", action="append",
                        help="DESCRIPTION:QUANTITY:UNIT_PRICE (repeatable)")
    parser.add_argument("--vat", default="0", help="VAT percentage, 0-100")
    parser.add_argument("--number", default="")
    parser.add_argument("--format", choices=("text", "json"), default="text")
    parser.add_argument("--output", type=Path)
    return parser


def prompt_invoice() -> Invoice:
    print("Interactive invoice mode (leave item blank when finished).")
    customer = input("Customer [Walk-in customer]: ").strip() or "Walk-in customer"
    items = []
    while True:
        value = input("Item DESCRIPTION:QUANTITY:UNIT_PRICE: ").strip()
        if not value:
            break
        items.append(parse_item(value))
    if not items:
        raise ValueError("at least one item is required")
    vat = input("VAT percentage [0]: ").strip() or "0"
    return Invoice(customer, items, parse_decimal(vat, "vat rate"))


def main(argv: list[str] | None = None) -> int:
    raw_argv = sys.argv[1:] if argv is None else argv
    if not raw_argv:
        from app_paths import assets_dir, data_dir
        from main_menu import launch_gui
        data_dir()
        assets_dir()
        launch_gui()
        return 0
    args = build_parser().parse_args(raw_argv)
    try:
        invoice = (Invoice(args.customer, [parse_item(value) for value in args.item],
                           parse_decimal(args.vat, "vat rate"), args.number)
                   if args.item else prompt_invoice())
        content = json.dumps(invoice.to_dict(), indent=2) if args.format == "json" else invoice.to_text()
        if args.output:
            args.output.write_text(content + "\n", encoding="utf-8")
        else:
            print(content)
        return 0
    except (OSError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
