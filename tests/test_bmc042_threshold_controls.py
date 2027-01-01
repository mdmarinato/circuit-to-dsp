"""Original input reference and independent Loop/Time switch states."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc042_threshold_controls import ROOT,reference,LIMIT

class BMC042ThresholdControlsTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc042-threshold-controls-874.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"18ed6fa90d88c401c5055608be60f1a798a54ba5c73cc348e4ac4307d837d35b")
        r=json.loads(raw)
        self.assertEqual((r["passes"],len(r["rows"])),(108,108))
        self.assertLessEqual(max(q["error_v"]for q in r["rows"]),LIMIT)
        self.assertEqual(r["omitted_time_switch_error_v"],5.)
        self.assertFalse(r["actual_comparator_switching_or_MCU_logic_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_independent_switches(self):
        self.assertEqual(reference(5.,2.5,0.,(False,True))[-2:],[0.,5.])
        self.assertEqual(reference(5.,2.5,0.,(True,False))[-2:],[5.,0.])
