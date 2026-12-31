"""Exact hardware and firmware identity without executing any ELF."""
import json
from hashlib import sha256
from tempfile import TemporaryDirectory
from unittest import TestCase
from scripts.check_super_phrsr_intake import ROOT,HASHES,GIT_HASHES,pinned,elf_header

class SuperPHRSRIntakeTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-phrsr-intake-638.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"90ad1c34466939338f724c6f40ce388da443c75e4adb4681cc184de5027ece69")
        r=json.loads(raw)
        self.assertEqual(r["source_sha256"],HASHES)
        self.assertEqual(r["source_git_blob_sha1"],GIT_HASHES)
        self.assertEqual(len(HASHES),17)
        self.assertEqual({v["http"]for v in r["native"].values()},{415})
        self.assertEqual(r["author_pdf"]["/convert"]["http"],422)
        self.assertEqual([v["vector_objects"]for v in r["author_pdf"]["/circuit-graph"]["pages"]],[2008,1332])
        self.assertEqual((r["hardware_BOM_target"],r["firmware_project_config_target"]),("STM32F334K8","STM32F334K4Tx"))
        for key in ("firmware_executed_or_flashed","firmware_complete_source_archive_qualified",
                    "source_to_binary_reproducibility_qualified","native_pin_net_export_qualified","whole_circuit_DSP_qualified"):
            self.assertFalse(r[key])
    def test_negative(self):
        with TemporaryDirectory()as tmp:
            with self.assertRaises(ValueError):pinned(tmp)
        with self.assertRaises(ValueError):elf_header(b"ELF")
    def test_catalog(self):
        d=json.loads((ROOT/"database/schematic-test-cases.json").read_text())
        r=next(c for c in d["cases"]if c["id"]=="ss-phrsr-r7")
        self.assertEqual(r["state"],"observed_blocked")
        self.assertEqual({a["sha256"]for a in r["assets"]},set(HASHES.values()))
        binary=[a for a in r["assets"]if a["format"]=="firmware_binary"]
        self.assertEqual(len(binary),1)
        self.assertEqual(binary[0]["sha256"],HASHES["firmware/PHRSR_2024.elf"])
        card=(ROOT/"web/source-catalog.html").read_text().split('id="case-ss-phrsr-r7"',1)[1].split("</details>",1)[0]
        self.assertNotIn('class="scoped-reference"',card)
        self.assertIn("not executed",card)
