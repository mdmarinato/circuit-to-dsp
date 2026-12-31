import json
from pathlib import Path
from unittest import TestCase
ROOT=Path(__file__).resolve().parents[1]
class WavefolderTopologyTests(TestCase):
    def test_exact_literal_contact_ledger_and_mutation_refusals(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-wavefolder-topology-348.json").read_text())
        self.assertEqual(len(r["ledger"]),60);self.assertEqual(sum(len(v["contacts"]) for v in r["ledger"]),172)
        self.assertEqual(len(r["complementary_cells"]),4)
        p={v["ref"]:v for v in r["ledger"]}
        self.assertEqual(p["J3"]["contacts"]["TN"],"OUT-1");self.assertEqual(p["RV1"]["manufacturer_part"],"RD901F-*")
        self.assertEqual(p["U1"]["manufacturer_part"],"TL074BCN");self.assertEqual(p["U2"]["manufacturer_part"],"TL072BCP")
        for cell in r["complementary_cells"]:
            a,b=p[cell["pnp"]],p[cell["npn"]]
            self.assertEqual(a["manufacturer_part"],"2N3906TAR");self.assertEqual(b["manufacturer_part"],"2N3904 PBFREE")
            self.assertEqual(a["contacts"]["2"],b["contacts"]["2"]);self.assertEqual(a["contacts"]["3"],b["contacts"]["3"])
            self.assertNotEqual(a["contacts"]["1"],b["contacts"]["1"])
        self.assertEqual(len(r["negative_controls"]),6);self.assertTrue(all(v["refused"] for v in r["negative_controls"]))
        self.assertFalse(r["source_certified"]);self.assertFalse(r["whole_circuit_DSP_qualified"]);self.assertEqual(r["physical_fidelity"],"not_run")
