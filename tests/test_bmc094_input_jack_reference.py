"""Preserve visible grounded normal and separate vendor candidate contact roles."""
import json
from hashlib import sha256
from tempfile import TemporaryDirectory
from unittest import TestCase
from pathlib import Path
from scripts.check_bmc094_input_jack_reference import ROOT, PRIOR, JACK_PRIOR, JACK_SHA, measure


class BMC094InputJackReferenceTest(TestCase):
    def test_receipt_and_missing_source(self):
        raw=(ROOT/"database/source-revision-audits/bmc094-input-jack-reference-717.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),
                         "99feb1ad46c368009f8851423a7b3edd84ac0700dc896b2f81c9653b22ad4c24")
        r=json.loads(raw)
        self.assertEqual((r["intake_sha256"],r["prior_linked_jack_sha256"],r["vendor_drawing_sha256"]),
                         (PRIOR,JACK_PRIOR,JACK_SHA))
        self.assertEqual(r["author_bom_quantity"],8)
        self.assertEqual(r["visible_channel_symbol_roles"],{"tip":"68k_input_series","normal":"ground","sleeve":"ground"})
        self.assertEqual(r["vendor_closed_pair"],[4,5])
        self.assertFalse(r["author_numbered_pin_mapping_obtained"])
        self.assertFalse(r["physical_contact_continuity_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        with TemporaryDirectory() as temp:
            with self.assertRaises(ValueError):
                measure(Path(temp),Path(temp)/"A-2557.pdf")
