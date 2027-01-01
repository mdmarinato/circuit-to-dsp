"""Numerical match cannot admit reverse-required diode current or unresolved ties."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc113_selector_states import ROOT,reference,deck
class BMC113SelectorTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc113-selector-states-1023.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"1b5146760768df46442aebc0a51ca87db5d86bde28f56158de6b48fb791748a0")
        r=json.loads(raw)
        self.assertEqual((len(r["rows"]),r["passes"],r["reverse_required_current_refusals"],r["exact_tie_branch_refusals"]),(72,72,12,12))
        for q in r["rows"]:
            w=reference(*q["input_v"],q["selector"],q["imposed_drop_v"],q["load_ohm"])
            self.assertLessEqual(max(abs(a-b)for a,b in zip(q["actual"],w)),r["limit_v_or_a"])
            self.assertEqual(q["forward_current_condition"],q["actual"][-1]>=0)
        with self.assertRaises(ValueError):deck(0,0,"HIGH",.5,10000)
        self.assertFalse(r["actual_loser_overload_and_diode_states_qualified"])
