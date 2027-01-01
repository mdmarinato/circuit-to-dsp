"""Source conflicts and incomplete native package assignment remain explicit."""
import json
from hashlib import sha256
from tempfile import TemporaryDirectory
from unittest import TestCase
from scripts.check_bmc086_intake import ROOT,HASHES,pinned


class BMC086IntakeTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc086-intake-772.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"4f11506ba58650e5cc2d24495f6e225f37e411168e491d0b3d285033238e8fea")
        r=json.loads(raw)
        self.assertEqual(r["source_sha256"],HASHES)
        self.assertEqual((r["visible_diode_count"],r["visible_diodes_per_column"],r["visible_diode_columns"]),(32,8,4))
        self.assertTrue(r["author_index_claims_15v_compatible"])
        self.assertTrue(r["BOM_15v_untested"])
        self.assertEqual(r["optional_15v_freq_wiper_resistor_ohm"],[120000,150000])
        self.assertEqual(r["CV_inputs_prose_count"],2)
        self.assertEqual(r["CV_wirepads_visible"],["CVIN"])
        self.assertEqual(r["BOM_jacks"],3)
        self.assertTrue(r["input_prose_AC_coupled"])
        self.assertFalse(r["visible_entry_cap_before_first_amplifier"])
        self.assertEqual(r["author_pdf"]["/circuit-graph"]["http"],422)
        self.assertEqual(r["author_pdf"]["/convert"]["http"],422)
        self.assertEqual(r["author_pdf"]["/schematic-review?page=2"]["status"],"needs_review")
        self.assertFalse(r["native_pin_net_export_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        with TemporaryDirectory() as td:
            with self.assertRaises(ValueError):pinned(td)

    def test_catalog(self):
        d=json.loads((ROOT/"database/schematic-test-cases.json").read_text())
        r=next(c for c in d["cases"]if c["id"]=="bmc086-diode-high-pass-vcf")
        self.assertEqual(r["state"],"observed_review")
        self.assertEqual({a["sha256"]for a in r["assets"]},set(HASHES.values()) | {"6d11482db69bc6a7f3fb7418f35c5eee4d14aed0d75c472f7f944cb5fa7902a7"})
        card=(ROOT/"web/source-catalog.html").read_text().split('id="case-bmc086-diode-high-pass-vcf"',1)[1].split("</details>",1)[0]
        for text in ("single CVIN wirepad","no entry coupling capacitor","BOM note says untested","all50 prior bias refusals retained","Actual loop stability","161 logical terminal incidences","22 repeated-root refusals retained","192,000 per host"):
            self.assertIn(text,card)
        self.assertNotIn('class="scoped-reference"',card)
        for evidence in ("bmc086-input-sum-773.json","bmc086-cutoff-control-774.json","bmc086-diode-columns-775.json","bmc086-linearized-stages-776.json","bmc086-linearized-stages-776.json.gz","bmc086-closed-linear-loop-777.json","bmc086-closed-linear-loop-777.json.gz","bmc086-visible-connectivity-779.json","bmc086-linear-loop-poles-780.json","bmc086-linear-loop-transient-781.json","ideal-hp-loop-runtime-782.json","ideal-hp-loop-holdout-783.json","ideal-hp-loop-coefficients-789.json"):
            self.assertIn(evidence,card)
