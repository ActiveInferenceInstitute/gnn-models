"""Reproduce the catalog study offline; optionally qualify against an exact core checkout."""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.sax.saxutils import escape

try:
    from plates import plates
except ModuleNotFoundError:
    from scripts.plates import plates

from gnn_models.catalog import Catalog, CatalogError, json_object, posterior

ROOT = Path(__file__).resolve().parents[1]
CENSUS = ROOT / "evidence/upstream-corpus.json"
SUCCESSOR_REVISION = "f3645690ecc6defaabfa243ea64ecc8d9e16ac05"
CATALOG_TREE = "57daa7e93fc4fd6cee44d95a341434c5ae4c0a63"


def pretty(obj):
    return json.dumps(obj, indent=2, ensure_ascii=False) + "\n"


def core_revision(catalog, git):
    """Accept the pinned catalog revision or its tree-identical successor."""
    pin = catalog.manifest["revision"]
    head = git("rev-parse", "HEAD").decode().strip()
    if head != pin:
        tree = git("rev-parse", "HEAD^{tree}").decode().strip()
        if tree != CATALOG_TREE:
            raise ValueError(
                f"Use a clean core reader checkout at {pin} or its tree-identical successor {SUCCESSOR_REVISION}"
            )
    if git("status", "--porcelain", "--", "src/gnn"):
        raise ValueError(f"Use a clean core reader checkout at {pin}")
    return head


def upstream(catalog, core, python):
    def git(*args):
        return subprocess.check_output(["git", "-C", core, *args])

    pin = catalog.manifest["revision"]
    revision = core_revision(catalog, git)
    paths = git("ls-tree", "-r", "--name-only", revision, "input/gnn_files").decode().splitlines()
    paths = [p for p in paths if p.endswith(".md") and Path(p).stem not in {"README", "INDEX", "AGENTS"}]
    env = os.environ.copy()
    env["PYTHONPATH"] = os.pathsep.join(filter(None, [str(core.resolve() / "src"), env.get("PYTHONPATH")]))
    with TemporaryDirectory() as tmp:
        for key, entry in catalog.entries.items():
            path = entry["upstream_path"]
            if path not in paths:
                raise ValueError(f"{key}: upstream path is absent from the source tree: {path}")
            raw = git("show", f"{revision}:{path}")
            if raw != catalog.asset(key, "source"):
                raise ValueError(f"{key} differs from the Git source")
            target = Path(tmp) / Path(path).name
            target.write_bytes(raw)
            result = subprocess.run([python, "-m", "gnn.model_record", target], env=env, cwd=tmp,
                                    check=True, capture_output=True)
            fresh = json_object(result.stdout)
            bundled = json_object(catalog.asset(key, "record"))
            # In v6 the extractor reports "unknown" from a bare source checkout
            # and the distribution version from a wheel. Preserve both raw records.
            for payload in (fresh, bundled):
                extractor_version = payload["extraction"].pop("gnn_version")
                if extractor_version not in ("unknown", payload["gnn"]["version"]):
                    raise ValueError(f"{key}: inconsistent extractor version")
            if fresh["gnn"]["version"] != bundled["gnn"]["version"]:
                raise ValueError(f"{key}: reader package versions differ")
            # Editable and VCS distributions can report different installation metadata.
            # Full gnn (checkout metadata) and ontology_resolution (local ontology lookup) are excluded.
            for field in ("schema", "source", "model", "extraction", "extraction_errors",
                          "model_kinds", "compliant", "compliance", "typecheck", "parse"):
                if fresh[field] != bundled[field]:
                    raise ValueError(f"{key}: fresh core differs for {field}")
    return {"revision": pin, "paths": paths}


def negative_controls(catalog):
    factorized = json_object(catalog.asset("factorized_posterior", "record"))
    noisy = json_object(catalog.asset("two_state_bistable", "record"))
    impossible = json_object(catalog.asset("simple_mdp", "record"))
    impossible["extraction"]["D_vector"] = [1, 0, 0, 0]
    results = {}
    for label, record, observed in [("factorized-as-flat", factorized, 0),
                                    ("out-of-range", noisy, 2),
                                    ("zero-probability", impossible, 2)]:
        try:
            posterior(record, observed)
        except CatalogError as error:
            results[label] = str(error)
        else:
            raise ValueError(f"Negative control unexpectedly passed: {label}")
    return results


def chart(single_factor_results):
    rows = []
    for result in single_factor_results:
        values = result["result"]["posterior"]
        for state, fraction in enumerate(values):
            rows.append((result["id"], state, fraction))
    from fractions import Fraction
    height = 78 + 38 * len(rows)
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 720 {height}" role="img">',
           '<title>Exact probability by model and latent-state index</title>',
           f'<rect width="720" height="{height}" fill="white"/>',
           '<g font-family="DejaVu Sans,sans-serif" fill="#171717" font-size="16">',
           '<text x="18" y="28">Posterior given one observation</text>']
    for i, (name, state, value) in enumerate(rows):
        y = 63 + 38 * i
        width = float(Fraction(value)) * 300
        svg.extend([f'<text x="18" y="{y}">{escape(name)} · state {state}</text>',
                    f'<line x1="281" y1="{y-5}" x2="581" y2="{y-5}" stroke="#dadada"/>',
                    f'<rect x="281" y="{y-13}" width="{width:g}" height="17" fill="#414141"/>',
                    f'<text x="605" y="{y}">{escape(value)}</text>'])
    return "\n".join([*svg, '</g></svg>\n'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--core", type=Path)
    parser.add_argument("--reader", default=sys.executable)
    parser.add_argument("--write", action="store_true", help="replace generated evidence after inspection")
    args = parser.parse_args()
    catalog = Catalog()
    census = upstream(catalog, args.core, args.reader) if args.core else json_object(CENSUS.read_bytes())
    if census["revision"] != catalog.manifest["revision"]:
        raise ValueError("Census revision differs from the catalog")
    results = [catalog.verify(key) for key in catalog.entries]
    flat = [row for row in results if "posterior" in row["result"]]
    refusals = negative_controls(catalog)
    variables = {"CANDIDATES": len(census["paths"]), "SELECTED": len(results),
                 "FRACTION": f'{100 * len(results) / len(census["paths"]):g}%',
                 "NEGATIVE_CONTROLS": len(refusals), "BISTABLE": ", ".join(next(
                     r["result"]["posterior"] for r in flat if r["id"] == "two_state_bistable"))}
    files = {CENSUS: pretty(census), ROOT/"evidence/study.json": pretty(
        {"schema": "gnn-model-study/v1", "revision": census["revision"], "cases": results,
         "refusals": refusals}), ROOT/"evidence/variables.json": pretty(variables),
        ROOT/"docs/manuscript/figures/observation.svg": chart(flat)}
    for name, drawing in plates(census, catalog, results).items():
        files[ROOT / 'docs/manuscript/figures' / name] = drawing
    for path, contents in files.items():
        if args.write:
            path.write_text(contents, encoding="utf-8")
        elif path.read_text(encoding="utf-8") != contents:
            raise ValueError(f"Evidence drifted: {path.relative_to(ROOT)}")
    print(f"Verified {len(results)} models, {len(refusals)} negative controls and {len(census['paths'])} candidate paths")


if __name__ == "__main__":
    main()
