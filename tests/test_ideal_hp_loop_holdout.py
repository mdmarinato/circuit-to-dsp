"""All previously unused supported resistance values receive a true holdout."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_ideal_hp_loop_holdout import ROOT,PRIOR,GRAPH,RATE,FRAMES,source,stimulus


class IdealHPLoopHoldoutTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/ideal-hp-loop-holdout-783.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"6d707fd4d544a9e9f5828faa4090f234c2e720a904a783100b6c4f54d7a091ee")
        r=json.loads(raw)
        self.assertEqual((r["prior_runtime_sha256"],r["graph_sha256"]),(PRIOR,GRAPH))
        previous=json.loads((ROOT/"database/source-revision-audits/ideal-hp-loop-runtime-782.json").read_text())
        graph=json.loads((ROOT/"database/source-revision-audits/bmc086-diode-columns-775.json").read_text())
        seen={x["imposed_incremental_resistance_ohm"]for x in previous["rows"]}
        remaining={x["segment_resistance_ohm"]for x in graph["rows"]if x.get("pass_all")is True}-seen
        self.assertEqual({x["imposed_incremental_resistance_ohm"]for x in r["rows"]},remaining)
        self.assertEqual((r["passes"],r["scalar_comparisons_per_host"]),(5,5*FRAMES*4))
        for row in r["rows"]:
            self.assertEqual(sha256(source(row["imposed_incremental_resistance_ohm"],row["resonance_fraction"]).encode()).hexdigest(),row["source_sha256"])
            self.assertLessEqual(row["native_max_error_v"],r["limit_v"])
        self.assertEqual(r["prior_refused_bias_conditions_retained"],50)
        self.assertFalse(r["whole_circuit_DSP_qualified"])
