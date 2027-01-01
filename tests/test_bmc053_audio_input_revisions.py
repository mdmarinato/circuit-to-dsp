"""The different original designs cannot be collapsed into one input network."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc053_audio_input_revisions import ROOT,PRIOR,PRIOR_SHA
class BMC053AudioRevisionTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc053-audio-input-revisions-931.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"54c68a2e82e0ce118e14fb9bd97642cddd865e67d3372ea7be9d836100a9a414")
        r=json.loads(raw)
        self.assertEqual(sha256(PRIOR.read_bytes()).hexdigest(),PRIOR_SHA)
        self.assertEqual((len(r["rows"]),r["passes"]),(30,30))
        a,b=r["midpoint_5v_revision1_revision2"]
        self.assertGreater(b[1]/a[1],17)
        self.assertFalse(r["actual_OTA_input_impedance_and_transconductance_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
