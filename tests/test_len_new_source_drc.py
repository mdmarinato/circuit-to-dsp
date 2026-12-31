import json
from pathlib import Path
from unittest import TestCase

ROOT=Path(__file__).resolve().parents[1]

class NewLenSourceDRCTests(TestCase):
    def test_actual_same_revision_drc_findings_remain_unwaived(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-new-source-drc-228.json").read_text())
        expected={"Mixer1":(66,9,66,1),"Attenuverter":(93,18,74,2)}
        self.assertEqual({x["module"] for x in r["checks"]},set(expected))
        for x in r["checks"]:
            self.assertEqual(x["status"],"observed")
            v=x["result"];g=v["groups"]
            self.assertEqual(v["exit_code"],5)
            self.assertEqual((g["violations"]["count"],g["unconnected_items"]["count"],g["schematic_parity"]["count"],
                              v["native_dependencies"]["reachable_file_count"]),expected[x["module"]])
            self.assertFalse(v["native_dependencies"]["source_certified"])
        a=next(x["result"] for x in r["checks"] if x["module"]=="Attenuverter")
        self.assertIn({"type":"starved_thermal","severity":"error","count":1},a["groups"]["violations"]["types"])
        self.assertFalse(r["source_certified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
