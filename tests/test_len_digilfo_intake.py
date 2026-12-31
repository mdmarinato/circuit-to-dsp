"""Exact legacy DigiLFO source and unannotated original capacitors."""
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from scripts.check_len_digilfo_intake import ROOT,HASHES,GIT_HASHES,REVISION,pinned

class LenDigiLFOIntakeTest(TestCase):
    def test_exact_original_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-digilfo-intake-563.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"fd66f686a4ffbdae2a52cafec083097e5cbdde388deca4573e5232d0c8a61bed")
        r=json.loads(raw);self.assertEqual(r["source_revision"],REVISION);self.assertEqual(r["source_sha256"],HASHES);self.assertEqual(r["source_git_blob_sha1"],GIT_HASHES)
        i=r["literal_legacy_inventory"];self.assertEqual((i["literal_component_unit_blocks"],i["unique_non_power_refs"],i["power_symbol_blocks"],i["local_symbol_definitions"]),(110,58,47,31))
        self.assertEqual(i["external_DAC_symbol_references"],{"Analog_DAC:MCP4821":1,"Analog_DAC:MCP4822":1})
        self.assertEqual({x["stamp"]for x in i["unannotated_duplicate_capacitor_declarations"]},{"610DAFA9","610DB012"})
        self.assertEqual({x["reference"]for x in i["unannotated_duplicate_capacitor_declarations"]},{"C?"})
        for k in("original_CAD","exact_local_library_alias_diagnostic"):
            self.assertEqual((r[k]["exit_code"],r[k]["sheets"],r[k]["components"],r[k]["net_count"],r[k]["contact_count"]),(0,2,0,0,0))
            self.assertEqual(r[k]["qualification"],"refused")
        self.assertEqual(r["source_license"],"CC BY 4.0");self.assertEqual(len(r["original_firmware_and_generator_MIT_style_permission_files"]),3)
        self.assertFalse(r["firmware_compilation_or_execution_qualified"]);self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_invalid_source_refused(self):
        with TemporaryDirectory()as t:
            d=Path(t)
            with self.assertRaises(ValueError):pinned(d)
            (d/"README.md").write_text("not original")
            with self.assertRaises(ValueError):pinned(d)
