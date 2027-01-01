"""Original CHORUS intake must never confuse file identity with executable fidelity."""
import json
from hashlib import sha256
from tempfile import TemporaryDirectory
from unittest import TestCase
from scripts.check_super_chorus_intake import ROOT,ASSETS,pinned,elf_header

class SuperChorusIntakeTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-chorus-intake-799.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"888d50dd8ae15ef05828f636313e0ae3aace83dc711b5ea223a5ea5dc8ca5577")
        r=json.loads(raw)
        self.assertEqual(r["source_assets"],ASSETS)
        self.assertEqual(len(ASSETS),29)
        self.assertEqual({x["http"]for x in r["native"].values()},{415})
        self.assertEqual(r["firmware_ELF_header"]["entry_hex"],"0x8002a95")
        self.assertEqual(r["hardware_BOM_target"],"STM32G431KBU3")
        self.assertEqual(r["firmware_project_config_target"],"STM32G431KBUx")
        for k in ("firmware_executed_or_flashed","firmware_complete_source_archive_qualified","source_to_binary_reproducibility_qualified","native_pin_net_export_qualified","whole_circuit_DSP_qualified"):
            self.assertFalse(r[k])
    def test_negative(self):
        with TemporaryDirectory()as d:
            with self.assertRaises(ValueError):pinned(d)
        with self.assertRaises(ValueError):elf_header(b"ELF")
    def test_catalog(self):
        d=json.loads((ROOT/"database/schematic-test-cases.json").read_text())
        r=next(c for c in d["cases"]if c["id"]=="ss-chorus-r1")
        self.assertEqual(r["state"],"observed_blocked")
        from scripts.check_super_chorus_archive import EXTRA
        expected={a["sha256"]for a in ASSETS.values()}|{a["sha256"]for k,a in EXTRA.items()if not k.endswith(".map")}
        expected.add("c2e903e3de4b05c0b5d77e5bfda037ce65e8652c41f7a4fe092f6893c870f6e9")
        from scripts.check_super_chorus_arm_mux import EXTRA as MUX_EXTRA
        expected.update(a["sha256"]for a in MUX_EXTRA.values())
        self.assertEqual({a["sha256"]for a in r["assets"]},expected)
        self.assertEqual(len(r["assets"]),36)
        card=(ROOT/"web/source-catalog.html").read_text().split('id="case-ss-chorus-r1"',1)[1].split("</details>",1)[0]
        self.assertNotIn('class="scoped-reference"',card)
        for token in ("HTTP 415","STM32G431KBU3","not executed","super-chorus-intake-799.json","26,602","0.5","0.01","208,621 refused","1,982,400/1,982,400","1,464,000/1,464,000","super-chorus-arm-lerp-807.json.gz","super-chorus-portable-js-813.json"):
            self.assertIn(token,card)
