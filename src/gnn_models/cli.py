"""Installed CLI. Data commands write raw assets to stdout for downstream tools."""
import argparse
import json
import sys
from fractions import Fraction

from .catalog import Catalog
from .controlled import ControlledReference, compare_actions
from .decision import decision


def main(argv=None):
    parser = argparse.ArgumentParser(prog="gnn-models")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("list", help="list reference models and their provenance")
    for name in ("show", "source", "record"):
        sub.add_parser(name).add_argument("id")
    sub.add_parser("verify").add_argument("id", nargs="?")
    controlled = sub.add_parser("controlled", help="export or verify the controlled reference case")
    controlled.add_argument("asset", choices=["source", "record", "reference", "verify", "compare", "decision"])
    controlled.add_argument("--prior", help="prior probability of state 0 for compare or decision, e.g. 1/15")
    args = parser.parse_args(argv)
    try:
        if args.command == "controlled":
            reference = ControlledReference()
            data = reference.verify()
            if args.asset in ("compare", "decision"):
                try:
                    value = args.prior if args.prior is not None else data["D"][0]
                    prior = Fraction(value)
                except (ValueError, ZeroDivisionError) as exc:
                    raise ValueError("expected a rational prior in [0, 1]") from exc
                report = (compare_actions(data, prior) if args.asset == "compare"
                          else decision(data, prior))
                print(json.dumps(report, indent=2, allow_nan=False))
                return 0
            if args.prior is not None:
                parser.error("--prior applies only to controlled compare or decision")
            if args.asset == "verify":
                print("Controlled reference matches the source, record and rational posteriors.")
            else:
                sys.stdout.buffer.write(reference.asset(args.asset))
            return 0
        catalog = Catalog()
        if args.command == "list":
            sys.stdout.buffer.write(catalog.manifest_bytes)
            return 0
        elif args.command == "show":
            result = catalog.lookup(args.id)
        elif args.command == "verify":
            keys = [args.id] if args.id is not None else catalog.entries
            result = [catalog.verify(key) for key in keys]
        else:
            catalog.verify(args.id)
            sys.stdout.buffer.write(catalog.asset(args.id, args.command))
            return 0
    except (ValueError, OSError, KeyError, TypeError) as exc:
        print(f"gnn-models: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False))
    return 0
