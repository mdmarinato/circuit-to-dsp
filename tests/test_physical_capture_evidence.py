"""Inert synthetic receipt-validation cases: never physical evidence."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from scripts.check_physical_capture_evidence import check_receipt

ROOT = Path(__file__).resolve().parents[1]


class PhysicalReceiptTests(unittest.TestCase):
    def setUp(self):
        fixture = TemporaryDirectory()
        self.addCleanup(fixture.cleanup)
        self.home = Path(fixture.name)
        self.receipt = self.home / "receipt.json"
        # Declared physical schema is exercised solely as a parser test;
        # nothing written by this test has hardware provenance.
        self.case = {"version": 1, "kind": "physical_capture",
                     "provenance": "operator_declared_physical",
                     "as_built": {"revision": "INERT", "unit_id": "INERT", "record": self.part("revision")},
                     "model": self.part("model"),
                     "protocol": {"stimulus": "inert", "load": "inert", "controls": "inert",
                                  "routing": "inert", "procedure": self.part("protocol")},
                     "calibration": {"instrument": "inert",
                                     "performed_utc": "2000-01-01T00:00:00Z",
                                     "record": self.part("calibration"),
                                     "uncertainty": {"gain": {"value": 0.03, "unit": "dB"}}},
                     "predeclared_limits": {"frozen_utc": "2000-01-02T00:00:00Z",
                                            "record": self.part("limits"),
                                            "criteria": {"gain": {"operator": "<=", "value": 0.1, "unit": "dB"}}},
                     "fit": [self.pair("fit")], "held_out": [self.pair("held-out")]}

    def part(self, label):
        payload = ("SYNTHETIC PARSER TEST ONLY:" + label).encode()
        name = label + ".txt"
        (self.home / name).write_bytes(payload)
        return {"path": name, "sha256": hashlib.sha256(payload).hexdigest()}

    def pair(self, name):
        return {"id": name, "captured_utc": "2000-01-03T00:00:00Z", "sample_rate_hz": 48000,
                "conditions": "inert", "input": self.part(name + "-in"), "output": self.part(name + "-out")}

    def write(self, data):
        self.receipt.write_text(json.dumps(data))

    def rejected(self, mutate, regex):
        case = deepcopy(self.case)
        mutate(case)
        self.write(case)
        with self.assertRaisesRegex(ValueError, regex):
            check_receipt(self.receipt)

    def test_cli_reports_hashes_but_never_hardware_or_fit_verified(self):
        self.write(self.case)
        raw = subprocess.check_output([sys.executable, "scripts/check_physical_capture_evidence.py",
                                       str(self.receipt)], cwd=ROOT, timeout=10)
        result = json.loads(raw)
        self.assertEqual(result["scope"], "metadata_and_file_hashes_only")
        self.assertEqual(result["receipt_sha256"], hashlib.sha256(self.receipt.read_bytes()).hexdigest())
        self.assertEqual(result["model_sha256"], self.case["model"]["sha256"])
        self.assertEqual((result["fit_pairs"], result["held_out_pairs"], result["artifacts"]), (1, 1, 9))
        for claim in ("hardware_verified", "fit_verified", "independence_verified"):
            self.assertIs(result[claim], False)

    def test_checked_declaration_digest_changes_without_changing_artifact_hashes(self):
        self.write(self.case)
        original = check_receipt(self.receipt)
        changes = (
            lambda d: d["predeclared_limits"]["criteria"]["gain"].update(value=0.2),
            lambda d: d["predeclared_limits"].update(frozen_utc="2000-01-02T01:00:00Z"),
        )
        for change in changes:
            candidate = deepcopy(self.case)
            change(candidate)
            self.write(candidate)
            changed = check_receipt(self.receipt)
            self.assertNotEqual(original["receipt_sha256"], changed["receipt_sha256"])
            self.assertEqual(changed.pop("receipt_sha256"), hashlib.sha256(self.receipt.read_bytes()).hexdigest())
            self.assertEqual(changed, {k: v for k, v in original.items() if k != "receipt_sha256"})

    def test_missing_role_pair_or_artifact_fails(self):
        self.rejected(lambda d: d.pop("as_built"), "receipt fields")
        self.rejected(lambda d: d["held_out"].clear(), "at least one held-out")
        self.rejected(lambda d: d["held_out"][0].pop("input"), "paired capture")
        self.rejected(lambda d: d["protocol"].pop("load"), "protocol fields")
        self.rejected(lambda d: d["model"].update(path="missing.txt"), "Missing evidence")

    def test_declared_synthetic_provenance_rejected(self):
        self.rejected(lambda d: d.update(provenance="synthetic"), "not synthetic")

    def test_holdout_measurement_ids_and_artifact_content_are_disjoint(self):
        self.rejected(lambda d: d["held_out"][0].update(id="FIT"), "Measurement ID reused")
        (self.home / "copy.txt").write_bytes((self.home / "fit-in.txt").read_bytes())
        self.rejected(lambda d: d["held_out"][0].update(input={
            "path": "copy.txt", "sha256": d["fit"][0]["input"]["sha256"]}), "Artifact reused")
        self.rejected(lambda d: d["held_out"][0].update(output=d["held_out"][0]["input"]), "Artifact reused")

    def test_hash_mismatch_and_local_path_escape_rejected(self):
        self.rejected(lambda d: d["model"].update(sha256="0" * 64), "SHA-256 differs")
        for path in ("../model.txt", str(self.home / "model.txt"), "./model.txt"):
            self.rejected(lambda d: d["model"].update(path=path), "clean relative")
        (self.home / "alias.txt").symlink_to(self.home / "model.txt")
        self.rejected(lambda d: d["model"].update(path="alias.txt"), "No symlinks")

    def test_limits_freeze_calibration_units_and_unknown_are_checked(self):
        self.rejected(lambda d: d["held_out"][0].update(captured_utc="2000-01-02T00:00:00Z"),
                      "limits freeze")
        self.rejected(lambda d: d["calibration"].update(performed_utc="2000-01-04T00:00:00Z"),
                      "predates")
        self.rejected(lambda d: d["calibration"]["uncertainty"]["gain"].update(unit="V"), "units must match")
        self.rejected(lambda d: d["calibration"]["uncertainty"]["gain"].update(value=float("nan")), "Invalid finite")
        self.rejected(lambda d: d.update(verified=True), "receipt fields")

    def test_duplicate_receipt_field_is_not_silently_overwritten(self):
        self.receipt.write_text('{"version":1,' + json.dumps(self.case)[1:])
        with self.assertRaisesRegex(ValueError, "Duplicate key"):
            check_receipt(self.receipt)
