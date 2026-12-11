"""Installed CLI. Data commands write raw assets to stdout for downstream tools."""
import argparse
import json
import sys

from .catalog import Catalog


def main(argv=None):
    parser = argparse.ArgumentParser(prog="gnn-models")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("list", help="list reference models and their provenance")
    for name in ("show", "source", "record"):
        sub.add_parser(name).add_argument("id")
    sub.add_parser("verify").add_argument("id", nargs="?")
    args = parser.parse_args(argv)
    try:
        catalog = Catalog()
        if args.command == "list":
            result = catalog.manifest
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
