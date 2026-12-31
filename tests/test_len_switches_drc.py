import json
from pathlib import Path
from unittest import TestCase
ROOT=Path(__file__).resolve().parents[1]
class SwitchesDRCTests(TestCase):
    def test_original_result_keeps_all_refusals(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-switches-drc-374.json").read_text())
        d=r["result"];g=d["groups"]
        self.assertEqual(d["exit_code"],5)
        self.assertEqual([g[k]["count"] for k in ("violations","unconnected_items","schematic_parity")],[126,16,102])
        self.assertEqual(sum(v["count"] for v in g["violations"]["types"] if v["severity"]=="error"),2)
        self.assertEqual(set(d["unconnected_reported_same_net_labels"]),
                         {"+12V","+5V","-12V","GND"}|{f"{k}-{i}" for k in ("LED","MUTE","SWITCH") for i in range(1,5)})
        self.assertFalse(d["copper_certified"]);self.assertFalse(r["source_certified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"]);self.assertEqual(r["physical_fidelity"],"not_run")
