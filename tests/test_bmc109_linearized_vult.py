"""Compiled small-signal state cannot hide original nonlinear failures."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc109_linearized_vult import ROOT
class BMC109LinearizedVultTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc109-linearized-vult-1017.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"ad608145b21b1fe1503b6ee628989e0ffa8edd000b0d0c0ddd6c17da460478ee")
        r=json.loads(raw)
        self.assertEqual((r["js_passes"],r["native_passes"],r["scalar_comparisons_per_host"]),(3,3,49152))
        self.assertEqual(r["original_nonlinear_refusals_retained"],2)
        self.assertFalse(r["actual_fitted_transfer_or_plugin_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
