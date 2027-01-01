"""All six candidate pinouts reconcile without claiming identical electrical behavior."""
import json
from unittest import TestCase
from scripts.check_bmc072_cmos_pin_candidates import ROOT,SOURCES,GROUPS
class BMC072CMOSPinTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc072-cmos-pin-candidates-1149.json").read_text())
        self.assertEqual(r["compatible_candidate_pinouts"],6)
        for q in r["rows"]:
            self.assertEqual(q["candidate_pdf_sha256"],SOURCES[q["population"]][1])
            self.assertEqual([tuple(g["input_pins"]+[g["output_pin"]])for g in q["gate_roles"]],list(GROUPS))
            self.assertEqual(q["supply_pins"],{"7":"VSS","14":"VDD"})
            self.assertEqual(q["source_grounded_unused_gate_ideal_output"],int(q["population"] in ("NAND","NOR","XNOR")))
        self.assertFalse(r["actual_installed_chip_analog_drive_threshold_and_timing_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
