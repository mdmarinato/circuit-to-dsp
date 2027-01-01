"""Guard the candidate's public links and prevent blocked cases becoming exports."""
import json
from pathlib import Path
from unittest import TestCase

ROOT = Path(__file__).resolve().parents[1]


class SourceBoundaries(TestCase):
    def test_consistent_version_and_release_links(self):
        version = json.loads((ROOT/"package.json").read_bytes())["version"]
        lock = json.loads((ROOT/"package-lock.json").read_bytes())
        self.assertEqual((lock["version"], lock["packages"][""]["version"]), (version, version))
        for name in ("web/circuit-studio.html", "README.md", "docs/install.md"):
            self.assertIn(f"/releases/tag/v{version}", (ROOT/name).read_text())
        self.assertIn(f"Circuit2DSP {version}", (ROOT/"web/monotron.html").read_text())
        notes = (ROOT/f"downloads/v{version}/README.md").read_text()
        for file in (f"circuit2dsp-{version}.tar.gz", f"circuit2dsp-{version}.zip", "poc-00.html", "SHA256SUMS.txt"):
            self.assertIn(f"/releases/download/v{version}/{file}", notes)

    def test_both_blocked_cards_include_each_review(self):
        registry = json.loads((ROOT/"database/schematic-test-cases.json").read_bytes())
        for id in ("bmc077-parallel-dac", "bmc076-common-input"):
            case = next(c for c in registry["cases"] if c["id"] == id)
            self.assertEqual(case["state"], "observed_blocked")
            receipts = list((ROOT/"database/source-revision-audits").glob(id[:6]+"-*.json"))
            self.assertTrue(receipts)
            for path in receipts:
                self.assertIn(str(path.relative_to(ROOT)), case["repo_evidence"])
                evidence = json.loads(path.read_bytes())
                self.assertIsNot(evidence.get("whole_circuit_DSP_qualified"), True)
