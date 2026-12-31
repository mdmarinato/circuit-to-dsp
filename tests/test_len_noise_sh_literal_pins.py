"""Exact historical library geometry and qualified orientation transforms."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_noise_sh_literal_pins import ROOT,POWER_SHA,POWER_COMMIT,coordinate


class LenNoiseSHLiteralPinsTests(TestCase):
    def test_exact_pin_coordinate_observation(self):
        raw=(ROOT/"database/source-revision-audits/len-noise-sh-literal-pins-534.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"ffb1a9a0e115bf402175ace58172b34b4171091e12b9ae19c2a0e39a36b0a33b")
        r=json.loads(raw);p=r["literal_pin_geometry"]
        self.assertEqual(r["official_power_symbol_sha256"],POWER_SHA)
        self.assertEqual(r["official_power_symbol_commit"],POWER_COMMIT)
        self.assertEqual((p["pin_declarations"],p["nonpower_pin_declarations"],p["power_pin_declarations"]),(281,236,45))
        self.assertEqual(p["coincident_pin_coordinate_groups"],8)
        self.assertEqual({(v["reference"],v["pin"],v["instances"])for v in p["repeated_nonpower_pin_identities"]},{("U3","7",2),("U3","14",2)})
        self.assertEqual(sum(v["external_official"]for v in p["pins"]),6)
        self.assertFalse(r["author_exact_power_library_verified"])
        self.assertFalse(r["net_connectivity_certified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_orientation_and_wrong_transform(self):
        self.assertEqual(coordinate((1200,2250),(1,0,0,1),(100,-150)),(1300,2100))
        self.assertEqual(coordinate((1200,2250),(0,1,1,0),(100,-150)),(1050,2350))
        for x in ((1,1,0,1),(0,0,0,0),(2,0,0,1)):
            with self.assertRaises(ValueError):coordinate((0,0),x,(1,1))
