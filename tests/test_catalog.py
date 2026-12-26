import json
import shutil
import subprocess
import sys
import unittest
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

from gnn_models.catalog import Catalog, CatalogError, json_object, posterior, sha256
from gnn_models.cli import main
from gnn_models.controlled import ControlledReference


class CatalogTests(unittest.TestCase):
    def setUp(self):
        self.catalog = Catalog()

    def test_reference_cases(self):
        expected = {"simple_mdp": ["0", "0", "1", "0"], "two_state_bistable": ["4/5", "1/5"]}
        for name, values in expected.items():
            self.assertEqual(self.catalog.verify(name)["result"]["posterior"], values)
        result = self.catalog.verify("factorized_posterior")["result"]
        self.assertEqual(result, {"states": [4, 2], "observations": [3, 2]})

    def test_duplicate_keys_and_nonfinite(self):
        for raw in ('{"a": 1, "a": 2}', '{"nested": [NaN]}', '{"likelihood": [1e900]}'):
            with self.assertRaises(CatalogError):
                json_object(raw)

    def test_tampering_and_inconsistent_binding(self):
        with TemporaryDirectory() as tmp:
            data = shutil.copytree(self.catalog.data, Path(tmp) / "data")
            path = data / "models/simple_mdp.md"
            path.write_bytes(path.read_bytes() + b"\n")
            changed = Catalog(data)
            with self.assertRaisesRegex(CatalogError, "source digest"):
                changed.verify("simple_mdp")
            changed.entries["simple_mdp"]["source_sha256"] = sha256(path.read_bytes())
            with self.assertRaisesRegex(CatalogError, "different source"):
                changed.verify("simple_mdp")

    def test_eligibility(self):
        multi = json_object(self.catalog.asset("factorized_posterior", "record"))
        with self.assertRaisesRegex(CatalogError, "factor"):
            posterior(multi, 0)
        with self.assertRaises(CatalogError):
            self.catalog.lookup("../../etc")
        record = json_object(self.catalog.asset("two_state_bistable", "record"))
        for obs in (-1, 2, True):
            with self.assertRaises(CatalogError):
                posterior(record, obs)
        record["extraction"]["A_matrix"][0][0] = 0.1
        with self.assertRaisesRegex(CatalogError, "sum"):
            posterior(record, 0)

    def test_installed_entrypoint_contract(self):
        for kind in ("source", "record"):
            out = subprocess.check_output([sys.executable, "-m", "gnn_models", kind, "simple_mdp"])
            self.assertEqual(out, self.catalog.asset("simple_mdp", kind))
        show = json.loads(
            subprocess.check_output([sys.executable, "-m", "gnn_models", "show", "simple_mdp"])
        )
        self.assertEqual(show, self.catalog.lookup("simple_mdp"))
        self.assertEqual(show["id"], "simple_mdp")
        self.assertEqual(show["reference"]["posterior"], ["0", "0", "1", "0"])
        verify = subprocess.check_output([sys.executable, "-m", "gnn_models", "verify"])
        self.assertEqual(len(json.loads(verify)), 3)
        bad = subprocess.run([sys.executable, "-m", "gnn_models", "record", "oops"], capture_output=True, check=False)
        self.assertEqual((bad.returncode, bad.stdout), (1, b""))

    def test_catalog_export_preserves_exact_raw_bytes(self):
        raw = self.catalog.data.joinpath("catalog.json").read_bytes()
        noncanonical = b" \n" + raw + b" \n"
        with TemporaryDirectory() as tmp:
            Path(tmp, "catalog.json").write_bytes(noncanonical)
            catalog = Catalog(tmp)
            output = BytesIO()
            with (
                patch("sys.argv", ["gnn-models", "list"]),
                patch("gnn_models.cli.Catalog", return_value=catalog),
                patch("sys.stdout", SimpleNamespace(buffer=output)),
            ):
                self.assertEqual(main(), 0)
                self.assertEqual(output.getvalue(), noncanonical)

    def test_requires_clean_extraction_independently_of_compliance(self):
        with TemporaryDirectory() as tmp:
            data = shutil.copytree(self.catalog.data, Path(tmp) / "data")
            record = data / "records/two_state_bistable.json"
            original = json_object(record.read_bytes())
            self.assertTrue(original["compliant"])
            original["extraction_errors"] = ["fixture extraction error"]
            record.write_text(json.dumps(original))
            candidate = Catalog(data)
            candidate.entries["two_state_bistable"]["record_sha256"] = sha256(record.read_bytes())
            with self.assertRaisesRegex(CatalogError, "clean extraction"):
                candidate.verify("two_state_bistable")

    def test_controlled_reference_two_actions_and_byte_exact_exports(self):
        controlled = ControlledReference()
        first, second = controlled.verify()["cases"]
        self.assertEqual(first["posteriors"], [["2/3", "1/3"], ["11/39", "28/39"]])
        self.assertEqual(second["posteriors"], [["2/3", "1/3"], ["11/144", "133/144"]])
        for asset in ("source", "record", "reference"):
            out = subprocess.check_output([sys.executable, "-m", "gnn_models", "controlled", asset])
            self.assertEqual(out, controlled.asset(asset))
