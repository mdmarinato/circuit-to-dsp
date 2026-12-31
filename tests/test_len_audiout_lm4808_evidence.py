import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_audiout_lm4808_evidence import PDF_SHA,PINS,pdf_identity,partitions
ROOT=Path(__file__).resolve().parents[1]


class AudioutLM4808EvidenceTests(TestCase):
    def test_part_pin_package_and_typical_limits_distinct(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-audiout-lm4808-285.json").read_text())
        self.assertEqual(r["pdf_sha256"],PDF_SHA)
        self.assertEqual(r["exact_part"],"LM4808MX/NOPB")
        self.assertEqual(r["manufacturer_pin_functions"],PINS)
        self.assertEqual(r["package"],"SOIC D0008A 8-pin")
        self.assertEqual(r["different_literal_pad_labels"],["2","3","5","6"])
        self.assertTrue(all(len(v)==2 and {p["type"] for p in v}=={"smd","thru_hole"} for v in r["board_numbered_pads"].values()))
        self.assertEqual(partitions({k:v[0]["net"] for k,v in r["board_numbered_pads"].items()}),partitions(r["source_pin_nets"]))
        self.assertEqual(r["operating_supply_range_v"],[2.,5.5])
        self.assertEqual(r["absolute_supply_max_v"],6.)
        self.assertEqual(r["no_load_supply_current_ma"],{"typical":1.2,"maximum":3.})
        self.assertEqual(r["output_power_mw_1khz_0_1pct_thdn"]["32ohm"],{"typical":70,"minimum":60})
        self.assertFalse(r["exact_vendor_model_retrieved"])
        self.assertFalse(r["actual_assembly_verified"])
        self.assertFalse(r["actual_headphone_drive_qualified"])
        with self.assertRaisesRegex(ValueError,"exact reviewed LM4808"):pdf_identity(__file__)
