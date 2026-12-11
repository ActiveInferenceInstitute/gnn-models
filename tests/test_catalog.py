import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from gnn_models.catalog import Catalog, CatalogError, json_object, posterior, sha256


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
        verify = subprocess.check_output([sys.executable, "-m", "gnn_models", "verify"])
        self.assertEqual(len(json.loads(verify)), 3)
        bad = subprocess.run([sys.executable, "-m", "gnn_models", "record", "oops"], capture_output=True)
        self.assertEqual((bad.returncode, bad.stdout), (1, b""))
