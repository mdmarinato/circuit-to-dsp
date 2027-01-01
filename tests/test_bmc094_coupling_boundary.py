"""Maintain the parallel capacitor topology and explicit load boundary."""
import json
import itertools
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc094_coupling_boundary import ROOT, PRIOR, DRIVES, LOADS, SHUNTS, FREQS, reference


class BMC094CouplingBoundaryTest(TestCase):
    def test_receipt(self):
        raw = (ROOT / "database/source-revision-audits/bmc094-coupling-boundary-711.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),
                         "08d3117144ae2bcfbcd999fae37dbe6207e34e4e2c1e4e127e9af1e6247c9ef3")
        r = json.loads(raw)
        self.assertEqual(r["prior_receipt_sha256"], PRIOR)
        self.assertEqual(r["passes"], 288)
        self.assertAlmostEqual(r["parallel_equivalent_f"],10.01e-6,places=16)
        self.assertEqual({(tuple(x["forced_drive"]),x["load_ohm"],tuple(x["side_shunts_ohm"]),x["frequency_hz"]) for x in r["rows"]},
                         set(itertools.product(DRIVES,LOADS,SHUNTS,FREQS)))
        for row in r["rows"]:
            want = reference(row["forced_drive"],row["load_ohm"],row["side_shunts_ohm"],row["frequency_hz"])
            actual = [complex(*v) for v in row["actual"]]
            self.assertLessEqual(max(abs(a-b) for a,b in zip(actual,want)),r["limit"])
        self.assertGreater(r["series_instead_of_parallel_error"], .7)
        self.assertTrue(r["pure_differential_DC_reference_missing"])
        self.assertFalse(r["physical_ground_return_and_connector_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
