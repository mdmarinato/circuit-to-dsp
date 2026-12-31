import json
from pathlib import Path
from unittest import TestCase
ROOT=Path(__file__).resolve().parents[1]
class ReviewedPinlessAttributionTests(TestCase):
    def test_exact_current_gate_refusals_not_electrical_contacts(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-reviewed-pinless-attribution-385.json").read_text())
        by={v["source"]:v for v in r["rows"]}
        for source,refs,count,contacts in (("Switches",{"A1","H3","H8"},106,326),("Filter2",{"H103"},75,238)):
            v=by[source]
            self.assertEqual(v["strict_gate"]["status"],"refused")
            self.assertEqual({p["ref"] for p in v["per_component_refused"]},refs)
            self.assertTrue(all(p["pinless"]["exclude_from_board"] for p in v["per_component_refused"]))
            self.assertEqual(v["per_component_accepted_count"],count)
            self.assertEqual(v["per_component_accepted_contacts"],contacts)
            self.assertEqual(v["literal_coverage"]["declared_unit_contacts"],contacts)
            self.assertFalse(v["source_certified"])
        self.assertFalse(r["general_pinless_waiver"])
        self.assertFalse(r["source_certified"]);self.assertEqual(r["physical_fidelity"],"not_run")
