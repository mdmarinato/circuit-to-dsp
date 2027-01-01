"""Preserve conditional trip equations and candidate slew comparisons separately."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc034_schmitt_boundary import ROOT,PROFILES,SQUARE,OFFSETS
class BMC034SchmittTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc034-schmitt-boundary-963.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"7ab9df3e03dcb7e0de5e8d878676083ce934bf1f7a2fa57c0555a35cbdfb8172")
        r=json.loads(raw)
        self.assertEqual((r["passes"],len(r["rows"]),r["above_candidate_typ_count"]),(36,36,12))
        self.assertEqual(len({(q["nominal_supply_v"],q["imposed_square_v"],q["offset_from_trip_v"])for q in r["rows"]}),len(PROFILES)*len(SQUARE)*len(OFFSETS))
        self.assertEqual(r["candidate_datasheet"]["revision"],"SLOS013D December 2026")
        self.assertFalse(r["actual_2015_or_2022_orderable_and_oscillator_frequency_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
