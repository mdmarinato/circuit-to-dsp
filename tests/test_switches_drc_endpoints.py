import json
from pathlib import Path
from unittest import TestCase
ROOT=Path(__file__).resolve().parents[1]
class SwitchesDRCEndpointTests(TestCase):
    def test_actual_drc_endpoint_and_connector_declarations_not_copper(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-switches-drc-endpoints-389.json").read_text())
        self.assertEqual(r["summary"]["exit_code"],5);self.assertEqual(len(r["rows"]),16)
        self.assertEqual({v["net"] for v in r["rows"]},set(r["summary"]["unconnected_reported_same_net_labels"]))
        self.assertTrue(r["all_labels_have_literal_mating_contacts"])
        self.assertEqual(sum(len(v["ends"]) for v in r["rows"]),32)
        self.assertEqual({v["net"] for v in r["rows"] if v["DRC_directly_between_mating_pads"]},{"MUTE-3"})
        self.assertFalse(r["actual_installed_mating_connection_qualified"]);self.assertFalse(r["copper_continuity_verified"])
        self.assertFalse(r["source_certified"]);self.assertEqual(r["physical_fidelity"],"not_run")
