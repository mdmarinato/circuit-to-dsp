"""Source-linked candidate jack roles are not native numbered contacts."""
import json
from hashlib import sha256
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest import TestCase
from scripts.check_bmc097_jack_reference import ROOT,PRIOR,JACK_PRIOR,JACK_SHA,measure


class BMC097JackReferenceTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc097-jack-reference-734.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"97a2c0f20b791bd5b5af3cb02bf6d251bfe8f8e3dc55d759ab53cc083878eecc")
        r=json.loads(raw)
        self.assertEqual((r["intake_sha256"],r["prior_jack_receipt_sha256"],r["vendor_pdf_sha256"]),(PRIOR,JACK_PRIOR,JACK_SHA))
        self.assertEqual(r["author_bom_quantity"],8)
        self.assertEqual(r["visible_return_normal_roles"],{"POSRET":"POSOUT","NEGRET":"NEGOUT"})
        self.assertEqual(r["vendor_closed_pair"],[4,5])
        self.assertFalse(r["author_symbol_contact_numbers_visible"])
        self.assertFalse(r["native_footprint_and_numbered_net_obtained"])
        self.assertFalse(r["actual_switching_and_polarity_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        with TemporaryDirectory()as temp:
            with self.assertRaises(ValueError):measure(Path(temp),Path(temp)/"A-2557.pdf")
