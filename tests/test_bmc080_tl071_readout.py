"""Retain the model failure population and enforce explicit DC rail sources."""
import gzip
import json
from hashlib import sha256
from unittest import TestCase

from scripts.check_bmc080_tl071_readout import ROOT,PRIOR,MODEL_SHA,CANDIDATE_CASES,FREQS,translated
from scripts.spice_decks import ac_deck
from scripts.check_bmc047_tl074_boundary import compare


class BMC080TL071ReadoutTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc080-tl071-readout-766.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"9618a7d03134ef62280be14acd25d2c59e388ff561e8270d142a09b53f2f79fa")
        s=json.loads(raw)
        packed=(ROOT/s["full_receipt_path"]).read_bytes();full=gzip.decompress(packed)
        self.assertEqual(sha256(packed).hexdigest(),s["full_receipt_gzip_sha256"])
        self.assertEqual(sha256(full).hexdigest(),s["full_receipt_uncompressed_sha256"])
        r=json.loads(full)
        self.assertEqual((r["original_refusal_receipt_sha256"],r["model_sha256"]),(PRIOR,MODEL_SHA))
        self.assertEqual((r["attempted_decks"],r["planned_frequency_cases"],r["passes"]),(96,768,372))
        self.assertEqual(len(r["rows"]),len(CANDIDATE_CASES)*len(FREQS))
        self.assertEqual(len(r["refused_decks"]),0)
        self.assertEqual((r["null_cases"],r["null_passes"]),(96,12))
        for row in r["rows"]:
            checks=[compare(complex(*a),complex(*b))for a,b in zip(row["actual"],row["ideal"])]
            self.assertEqual(row["pass"],all(c["pass"]for c in checks))
        self.assertEqual(sum(not row["pass"]for row in r["rows"]),396)
        self.assertFalse(r["native_POLY_engine_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])

    def test_explicit_dc_supply_survives_wrapper(self):
        placeholder=".subckt TL071 1 2 3 4 5\nRprobe 1 2 1meg\n.ends"
        wrapped=ac_deck(translated(placeholder,12.,(1.,-1.),(0.,0.),10000.))
        self.assertIn("Vrailp railp 0 DC 12.0",wrapped)
        self.assertIn("Vrailn railn 0 DC -12.0",wrapped)
        self.assertNotIn("RVrail",wrapped)
        self.assertIn("Xreadout inp inm railp railn raw TL071",wrapped)
