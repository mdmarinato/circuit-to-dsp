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
        further=json.loads((ROOT/"database/source-revision-audits/super-phrsr-firmware-identity-641.json").read_text())["additional_exact_firmware_assets"]
        expected=set(HASHES.values())|{v["sha256"]for k,v in further.items()if not k.endswith(".map")}
        self.assertEqual({a["sha256"]for a in r["assets"]},expected)
        self.assertEqual(len(expected),25)
        binary=[a for a in r["assets"]if a["format"]=="firmware_binary"]
        self.assertEqual(len(binary),3)
        self.assertIn(HASHES["firmware/PHRSR_2024.elf"],{a["sha256"]for a in binary})
        card=(ROOT/"web/source-catalog.html").read_text().split('id="case-ss-phrsr-r7"',1)[1].split("</details>",1)[0]
        self.assertNotIn('class="scoped-reference"',card)
        self.assertIn("not executed",card)
        for name in ("manufacturing-639","visual-firmware-640","firmware-identity-641","dac-output-642",
                     "dac-output-tl072-643","adc-panel-644","step-state-645","clock-events-646","static-timer-669","steady-clock-670"):
            path="database/source-revision-audits/super-phrsr-"+name+".json"
            self.assertIn(path,r["repo_evidence"])
            self.assertIn(path,card)
            receipt=json.loads((ROOT/path).read_text())
            self.assertFalse(receipt["whole_circuit_DSP_qualified"])
            self.assertEqual(receipt["physical_fidelity"],"not_run")
        for evidence in ("10,856","24 numerical refusals","60 synthetic double callback","VAOL-3MAE2","114,688 synthetic steady clock","51 selected Thumb instructions"):
            self.assertIn(evidence,r["observed"])
            self.assertIn(evidence,card)
