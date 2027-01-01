"""Read the bundled catalog and verify scientific and provenance assertions."""
from __future__ import annotations

import hashlib
import json
import math
from fractions import Fraction
from importlib.resources import files
from pathlib import Path


def sha256(data):
    return "sha256:" + hashlib.sha256(data).hexdigest()


class CatalogError(ValueError):
    """A source, record or scientific expectation failed its contract."""


def json_object(raw):
    def pairs(items):
        obj = {}
        for key, value in items:
            if key in obj:
                raise CatalogError(f"Duplicate JSON key {key!r}")
            obj[key] = value
        return obj

    def invalid(value):
        raise CatalogError(f"Non-finite JSON number {value}")

    def finite_float(text):
        value = float(text)
        if not math.isfinite(value):
            invalid(text)
        return value

    return json.loads(raw, object_pairs_hook=pairs, parse_constant=invalid, parse_float=finite_float)


def require_record_gates(record):
    """Require the independent parse, compliance and typecheck gates to pass."""
    for section, flag in (("parse", "success"), ("compliance", "valid"), ("typecheck", "valid")):
        gate = record.get(section)
        if not isinstance(gate, dict) or gate.get(flag) is not True:
            raise CatalogError(f"Record {section} gate requires {flag} to be true")


def posterior(record, observation):
    """Compute a single static observation update using exact decimal rationals."""
    extraction = record["extraction"]
    if (extraction["num_state_factors"], extraction["num_observation_modalities"]) != (1, 1):
        raise CatalogError("The single-factor observation update requires one state factor and one modality")
    likelihood = [[Fraction(str(v)) for v in row] for row in extraction["A_matrix"]]
    prior = [Fraction(str(v)) for v in extraction["D_vector"]]
    if not prior or min(prior) < 0 or sum(prior) != 1:
        raise CatalogError("Prior must be a categorical distribution")
    if not likelihood or any(len(row) != len(prior) or min(row) < 0 for row in likelihood):
        raise CatalogError("Likelihood shape or sign is invalid")
    if any(sum(column) != 1 for column in zip(*likelihood, strict=True)):
        raise CatalogError("Likelihood columns must each sum to one")
    if type(observation) is not int or not 0 <= observation < len(likelihood):
        raise CatalogError("Observation index is outside the likelihood")
    weights = [p * a for p, a in zip(prior, likelihood[observation], strict=True)]
    evidence = sum(weights)
    if not evidence:
        raise CatalogError("Observation has zero prior predictive probability")
    return [str(weight / evidence) for weight in weights]


class Catalog:
    def __init__(self, data=None):
        self.data = files("gnn_models").joinpath("data") if data is None else Path(data)
        self.manifest_bytes = self.data.joinpath("catalog.json").read_bytes()
        self.manifest = json_object(self.manifest_bytes)
        if self.manifest["schema"] != "gnn-model-catalog/v1":
            raise CatalogError("Unsupported catalog schema")
        rows = self.manifest["models"]
        self.entries = {item["id"]: item for item in rows}
        if len(self.entries) != len(rows):
            raise CatalogError("Duplicate model ID")
        for model_id in self.entries:
            if not model_id.isascii() or not model_id.replace("_", "").isalnum():
                raise CatalogError(f"Invalid model ID {model_id!r}")

    def lookup(self, model_id):
        if model_id not in self.entries:
            raise CatalogError(f"Unknown model {model_id!r}")
        return self.entries[model_id]

    def asset(self, model_id, kind):
        entry = self.lookup(model_id)
        directory, extension = {"source": ("models", "md"), "record": ("records", "json")}[kind]
        raw = self.data.joinpath(directory, f"{model_id}.{extension}").read_bytes()
        if sha256(raw) != entry[kind + "_sha256"]:
            raise CatalogError(f"{model_id} {kind} digest mismatch")
        return raw

    def verify(self, model_id):
        entry = self.lookup(model_id)
        source = self.asset(model_id, "source")
        record = json_object(self.asset(model_id, "record"))
        if (
            record["schema"] != "gnn-model-record/v1"
            or record["compliant"] is not True
            or record.get("extraction_errors") != []
        ):
            raise CatalogError("A compliant core model record with clean extraction is required")
        require_record_gates(record)
        if record["source"]["sha256"] != sha256(source) or record["source"]["bytes"] != len(source):
            raise CatalogError("Core record refers to different source bytes")
        extraction = record["extraction"]
        observed = {}
        for output, key in (("states", "state_factors"), ("observations", "observation_modalities")):
            observed[output] = [row["size"] for row in extraction[key] if row["role"] == "factor"]
        reference = entry["reference"]
        if "observation" in reference:
            observed["observation"] = reference["observation"]
            observed["posterior"] = posterior(record, reference["observation"])
        if observed != reference:
            raise CatalogError(f"{model_id} reference mismatch: {observed}")
        return {"id": model_id, "source_sha256": sha256(source), "result": observed}
