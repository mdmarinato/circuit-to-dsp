"""Original ROOM Rev1 native-file refusal and selected firmware identity."""
import json
from hashlib import sha256
from tempfile import TemporaryDirectory
from unittest import TestCase
from scripts.check_super_room_intake import ROOT,ASSETS,pinned
from scripts.check_super_room_clock import EXTRA
class SuperRoomIntakeTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-room-intake-818.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"257a6e7cc4d3a172dc721de15e656a1938e5d45c3eaa207b5fd218547dfdf979")
        r=json.loads(raw)
        self.assertEqual(r["source_assets"],ASSETS)
        self.assertEqual(len(ASSETS),41)
        self.assertEqual({x["http"]for x in r["native"].values()},{415})
        self.assertEqual(r["firmware_ELF_header"]["entry_hex"],"0x8000e81")
        for name in ("firmware_executed_or_flashed","firmware_complete_source_archive_qualified","source_to_binary_reproducibility_qualified","native_pin_net_export_qualified","whole_circuit_DSP_qualified"):
            self.assertFalse(r[name])
        with TemporaryDirectory()as t:
            with self.assertRaises(ValueError):pinned(t)
    def test_catalog(self):
        d=json.loads((ROOT/"database/schematic-test-cases.json").read_text())
        r=next(c for c in d["cases"]if c["id"]=="ss-room-r1")
        self.assertEqual(r["state"],"observed_blocked")
        self.assertEqual({a["sha256"]for a in r["assets"]},({a["sha256"]for k,a in ASSETS.items()if not k.endswith(".map")}|{a["sha256"]for a in EXTRA.values()}))
        card=(ROOT/"web/source-catalog.html").read_text().split('id="case-ss-room-r1"',1)[1].split("</details>",1)[0]
        self.assertIn("HTTP 415",card)
        self.assertIn("324/324",card)
        self.assertIn("96 legal ADC1",card)
        self.assertIn("64,240",card)
        self.assertIn("4,096/4,096",card)
        self.assertNotIn('class="scoped-reference"',card)
