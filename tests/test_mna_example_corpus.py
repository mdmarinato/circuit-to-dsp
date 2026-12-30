"""Freeze complete example membership and audit every eligible probe."""

import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts import check_mna_example_corpus as corpus


class CorpusTests(unittest.TestCase):
    def setUp(self):
        self.manifest = json.loads(corpus.MANIFEST.read_text())

    def test_complete_frozen_population(self):
        cases = corpus.population(corpus.ROOT, self.manifest)
        self.assertEqual(len(cases), 17)
        self.assertEqual({case["name"] for case, _ in cases if case["eligibility"] == "eligible"},
                         {"bridge_rc.cir", "loaded_rc.cir", "rc_high_pass.cir", "rc_low_pass.cir"})

    def test_digest_or_membership_drift_fails_before_audit(self):
        for mutation in ("changed", "missing", "unlisted"):
            with self.subTest(mutation=mutation), TemporaryDirectory() as tmp:
                root = Path(tmp)
                shutil.copytree(corpus.ROOT / "examples", root / "examples")
                path = root / "examples/bridge_rc.cir"
                if mutation == "changed":
                    path.write_bytes(path.read_bytes() + b"\n")
                elif mutation == "missing":
                    path.unlink()
                else:
                    (root / "examples/unlisted.cir").write_bytes(path.read_bytes())
                with patch.object(corpus.audit, "run") as audit, self.assertRaises(ValueError):
                    corpus.run(root, self.manifest)
                audit.assert_not_called()

    def test_dropped_probe_and_blocked_eligible_case_cannot_pass(self):
        first = next(case for case in self.manifest["cases"] if case["eligibility"] == "eligible")
        case_by_digest = {case["sha256"]: case for case in self.manifest["cases"]}
        for mutation in ("missing_probe", "blocked"):
            def simulated(data):
                case = case_by_digest[corpus.sha256(data).hexdigest()]
                probes = {name: {"passed": True} for name in case["probes"]}
                if case == first:
                    if mutation == "blocked":
                        return {"status": "blocked"}
                    probes.pop(next(iter(probes)))
                return {"status": "passed", "input_sha256": case["sha256"],
                        "probes": probes, "product": {"passed": True}}
            with self.subTest(mutation=mutation), patch.object(corpus.audit, "run", side_effect=simulated):
                result = corpus.run(manifest=self.manifest)
            self.assertEqual(result["status"], "incomplete")
            self.assertEqual(result["counts"]["passed"], 3)
            self.assertEqual(result["counts"]["out_of_scope"], 13)


@unittest.skipUnless((corpus.ROOT / "node_modules/.bin/vultc").is_file() and shutil.which("node"),
                     "Pinned Vult and Node required.")
class NumericCorpusTests(unittest.TestCase):
    def test_all_four_eligible_examples(self):
        result = corpus.run()
        self.assertEqual(result["status"], "passed")
        self.assertEqual(result["counts"], {"passed": 4, "failed": 0, "blocked": 0, "out_of_scope": 13})
        self.assertEqual(sum(len(case["audit"]["probes"]) for case in result["cases"]
                             if case["status"] == "passed"), 12)
