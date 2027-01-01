"""One-segment charging/decay preserves original DC graph refusals."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc101_envelope_segment_transient import ROOT,PRIOR,PRIOR_SHA

class BMC101EnvelopeSegmentTransientTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc101-envelope-segment-transient-906.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"9c04b1b5427977ce28492bf883ef1cb76cd39b512a6e6927cf15001ed13e064c")
        r=json.loads(raw)
        self.assertEqual(sha256(PRIOR.read_bytes()).hexdigest(),PRIOR_SHA)
        self.assertEqual((r["tested"],r["passes"],r["original_DC_domain_refusals_retained"]),(40,40,40))
        self.assertTrue(all(q["within_graph_segment"]for q in r["rows"]))
        self.assertEqual({q["direction"]for q in r["rows"]},{"charge","decay"})
        self.assertFalse(r["actual_diode_transition_capacitance_and_leakage_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
