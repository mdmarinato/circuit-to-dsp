import json
from pathlib import Path
from unittest import TestCase
ROOT=Path(__file__).resolve().parents[1]


class AudioutExtendedTailTests(TestCase):
    def test_selected_actual_longer_tail_and_native_refusals(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-audiout-extended-tail-291.json").read_text())
        self.assertEqual(len(r["hosts"]),5)
        expected={(48000,32768):(34,34,48),(48000,262144):(48,46,48),
                  (384000,32768):(42,36,56),(384000,262144):(48,36,56),(384000,1048576):(56,48,56)}
        for h in r["hosts"]:
            key=(h["rate"],h["samples"])
            a=[v for v in r["observations"] if (v["rate"],v["samples"])==key]
            self.assertEqual((sum(v["JS"]["pass"] for v in a),sum(v["native"]["pass"] for v in a),len(a)),expected[key])
        for rate,n in ((48000,262144),(384000,1048576)):
            a=[v for v in r["observations"] if v["rate"]==rate and v["samples"]==n]
            self.assertTrue(all(v["port"]=="common" for v in a if not v["native"]["pass"]))
        self.assertFalse(r["refit"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
