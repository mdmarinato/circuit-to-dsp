import json
from pathlib import Path
from unittest import TestCase
ROOT=Path(__file__).resolve().parents[1]
class RecentBlockedEvidenceTests(TestCase):
    def test_latest_evidence_linked_without_unblocking(self):
        r=json.loads((ROOT/"database/schematic-test-cases.json").read_text())
        cases={v["id"]:v for v in r["cases"]}
        for name,expected in (
            ("len-popp-wavefolder-v2",("len-wavefolder-input-amplifier-351.json","len-wavefolder-output-amplifier-352.json")),
            ("len-popp-filter2",("len-filter2-causal-holdout-368.json","len-filter2-transient-fir-373.json","len-pinned-reviewed-board-387.json")),
            ("len-popp-switches",("len-switches-topology-375.json","len-switches-input-normals-377.json","len-switches-logic-model-378.json","len-switches-semiconductor-evidence-381.json","len-pinned-reviewed-hierarchy-386.json","len-switches-drc-endpoints-389.json"))):
            c=cases[name];self.assertEqual(c["state"],"observed_blocked")
            for item in expected:
                link="database/source-revision-audits/"+item
                self.assertIn(link,c["repo_evidence"])
                self.assertTrue((ROOT/link).is_file())
