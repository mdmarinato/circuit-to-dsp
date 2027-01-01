"""All three documented outputs are checked independently for each population."""
import itertools
import json
from unittest import TestCase
from scripts.check_bmc072_truth_tables import ROOT,predict
class BMC072TruthTableTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc072-truth-tables-1142.json").read_text())
        self.assertEqual((len(r["rows"]),r["exact_rows"],r["matching_output_bits"]),(96,96,288))
        for kind in ("AND","OR","XOR","NAND","NOR","XNOR"):
            rows=[q for q in r["rows"]if q["population"]==kind]
            self.assertEqual({tuple(q["input_bits"])for q in rows},set(itertools.product((0,1),repeat=4)))
            for q in rows:self.assertEqual(predict(kind,q["input_bits"]),q["original_output_bits"])
        self.assertEqual(predict("NAND",[0,0,0,0]),[1,1,0])
        self.assertEqual(predict("NOR",[0,0,0,0]),[1,1,0])
        self.assertFalse(r["actual_logic_chip_population_analog_threshold_and_timing_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
