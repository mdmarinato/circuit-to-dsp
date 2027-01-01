"""Check held-out actual ngspice evidence without promoting the hardware."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_ideal_mx_mixer_holdout import ROOT, PRIOR, SPICE_PRIOR, fixtures


class IdealMXMixerHoldoutTest(TestCase):
    def test_receipt_and_all_observations(self):
        raw = (ROOT / "database/source-revision-audits/ideal-mx-mixer-holdout-707.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),
                         "4579909c7a64b778f36f86a81209b8747c8f098170328860afdbf708c3ac6f58")
        r = json.loads(raw)
        self.assertEqual((r["prior_receipt_sha256"], r["spice_receipt_sha256"]), (PRIOR, SPICE_PRIOR))
        self.assertEqual((r["frames"], r["passes"], r["scalar_comparisons_per_host"]), (140, 140, 1680))
        self.assertEqual([tuple(x["frame"]) for x in r["rows"]], fixtures())
        for row in r["rows"]:
            want = row["ngspice"]
            self.assertEqual(len(want), 12)
            for name in ("JS", "native"):
                actual = row[name]
                self.assertEqual(len(actual), 12)
                self.assertLessEqual(max(abs(a-b) for a,b in zip(actual[:11], want[:11])), r["voltage_limit_v"])
                self.assertLessEqual(abs(actual[-1]-want[-1]), r["current_limit_a"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        self.assertFalse(r["actual_expansion_hardware_qualified"])
