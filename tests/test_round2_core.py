import json
import shutil
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from gnn_models.catalog import Catalog, CatalogError, json_object, sha256
from gnn_models.controlled import ControlledReference


class CoreGateTests(unittest.TestCase):
    def setUp(self):
        self.catalog = Catalog()

    def test_bundled_catalog_and_controlled_records_verify(self):
        for model_id in self.catalog.entries:
            self.catalog.verify(model_id)
        ControlledReference().verify()

    def test_catalog_verify_requires_independent_gates(self):
        for section, flag in (
            ("parse", "success"),
            ("compliance", "valid"),
            ("typecheck", "valid"),
        ):
            with self.subTest(gate=f"{section}.{flag}"), TemporaryDirectory() as tmp:
                data = shutil.copytree(self.catalog.data, Path(tmp) / "data")
                record_path = data / "records/two_state_bistable.json"
                record = json_object(record_path.read_bytes())
                record[section][flag] = False
                record_path.write_text(json.dumps(record))
                candidate = Catalog(data)
                candidate.entries["two_state_bistable"]["record_sha256"] = sha256(record_path.read_bytes())
                with self.assertRaisesRegex(CatalogError, section):
                    candidate.verify("two_state_bistable")

    def _controlled_with_mutated_record(self, mutate):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        data = Path(tmp.name) / "controlled"
        shutil.copytree(ControlledReference().data, data)
        record_path = data / "controlled_observation.record.json"
        record = json_object(record_path.read_bytes())
        mutate(record)
        record_path.write_text(json.dumps(record))
        reference_path = data / "reference.json"
        reference = json_object(reference_path.read_bytes())
        reference["record_sha256"] = sha256(record_path.read_bytes())
        reference_path.write_text(json.dumps(reference))
        controlled = ControlledReference()
        controlled.data = data
        return controlled

    def test_controlled_verify_requires_independent_gates(self):
        for section, flag in (
            ("parse", "success"),
            ("compliance", "valid"),
            ("typecheck", "valid"),
        ):
            with self.subTest(gate=f"{section}.{flag}"):
                def mutate(record, section=section, flag=flag):
                    record[section][flag] = False

                with self.assertRaisesRegex(CatalogError, section):
                    self._controlled_with_mutated_record(mutate).verify()

    def test_controlled_verify_requires_single_factor_and_modality(self):
        for field in ("num_state_factors", "num_observation_modalities"):
            with self.subTest(field=field):
                def mutate(record, field=field):
                    record["extraction"][field] = 2

                with self.assertRaisesRegex(CatalogError, "one state factor and one observation modality"):
                    self._controlled_with_mutated_record(mutate).verify()
