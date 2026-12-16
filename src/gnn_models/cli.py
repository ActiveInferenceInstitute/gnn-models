"""Installed CLI. Data commands write raw assets to stdout for downstream tools."""
import argparse
import json
import sys
from fractions import Fraction

from .catalog import Catalog
from .controlled import ControlledReference, compare_actions
from .decision import decision
from .mixture import mixture_report
from .policy import policy_report
from .reports import report_decisions


def main(argv=None):
    parser = argparse.ArgumentParser(prog="gnn-models")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("list", help="list reference models and their provenance")
    for name in ("show", "source", "record"):
        sub.add_parser(name).add_argument("id")
    sub.add_parser("verify").add_argument("id", nargs="?")
    controlled = sub.add_parser("controlled", help="export or verify the controlled reference case")
    controlled.add_argument("asset", choices=["source", "record", "reference", "verify", "compare", "decision", "mixture", "policy", "reports"])
    controlled.add_argument("--prior", help="prior probability of state 0 for compare, decision, mixture, policy or reports, e.g. 1/15")
    controlled.add_argument(
        "--action-zero", nargs=2, metavar=("STATE0", "STATE1"),
        help="policy probabilities of action zero given each state (default 3/4 1/4)",
    )
    controlled.add_argument("--weight", help="mixture probability of action zero (default 1/2)")
    controlled.add_argument("--span", help="mixture logit range budget in nats (default 1)")
    controlled.add_argument("--defer-cost", help="cost of deferring a final classification in reports (default 1/4)")
    args = parser.parse_args(argv)
    try:
        if args.command == "controlled":
            reference = ControlledReference()
            data = reference.verify()
            if args.defer_cost is not None and args.asset != "reports":
                parser.error("--defer-cost applies only to controlled reports")
            if args.action_zero is not None and args.asset != "policy":
                parser.error("--action-zero applies only to controlled policy")
            if (args.weight is not None or args.span is not None) and args.asset != "mixture":
                parser.error("--weight and --span apply only to controlled mixture")
            if args.asset in ("compare", "decision", "mixture", "policy", "reports"):
                try:
                    value = args.prior if args.prior is not None else data["D"][0]
                    prior = Fraction(value)
                except (ValueError, ZeroDivisionError) as exc:
                    raise ValueError("expected a rational prior in [0, 1]") from exc
                if args.asset == "reports":
                    try:
                        cost = Fraction(args.defer_cost if args.defer_cost is not None else "1/4")
                    except (ValueError, ZeroDivisionError) as exc:
                        raise ValueError("expected a rational deferral cost in [0, 1]") from exc
                    report = report_decisions(data, prior, cost)
                elif args.asset == "policy":
                    try:
                        selection = tuple(map(Fraction, args.action_zero or ("3/4", "1/4")))
                    except (ValueError, ZeroDivisionError) as exc:
                        raise ValueError("expected rational selection probabilities") from exc
                    report = policy_report(data, prior, selection)
                elif args.asset == "mixture":
                    try:
                        weight = Fraction(args.weight if args.weight is not None else "1/2")
                        span = Fraction(args.span if args.span is not None else "1")
                    except (ValueError, ZeroDivisionError) as exc:
                        raise ValueError("expected a rational weight and span") from exc
                    report = mixture_report(data, prior, weight, span)
                elif args.asset == "compare":
                    report = compare_actions(data, prior)
                else:
                    report = decision(data, prior)
                print(json.dumps(report, indent=2, allow_nan=False))
                return 0
            if args.prior is not None:
                parser.error("--prior applies only to controlled compare, decision, mixture, policy or reports")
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
