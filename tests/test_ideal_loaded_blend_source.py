"""Exact immutable original generic source download, no binaries."""
import io,json,subprocess,tempfile,zipfile
from hashlib import sha256
from pathlib import Path
from unittest import TestCase
from scripts.build_ideal_loaded_blend_source import ROOT,TARGET,build,RECEIPT

class IdealLoadedBlendSourceTest(TestCase):
    def test_deterministic_source_and_compiler(self):
        raw=TARGET.read_bytes()
        self.assertEqual(raw,build())
        self.assertEqual(build(),build())
        with zipfile.ZipFile(io.BytesIO(raw))as z:
            self.assertEqual(set(z.namelist()),{"Circuit.vult","README.md","verification.json","manifest.json"})
            manifest=json.loads(z.read("manifest.json"))
            self.assertFalse(manifest["whole_circuit_DSP_qualified"])
            self.assertFalse(manifest["compiled_binary_included"])
            for name,m in manifest["members"].items():
                self.assertEqual(sha256(z.read(name)).hexdigest(),m["sha256"])
                self.assertEqual(len(z.read(name)),m["bytes"])
            with tempfile.TemporaryDirectory()as tmp:
                p=Path(tmp)/"Circuit.vult";p.write_bytes(z.read("Circuit.vult"))
                code=subprocess.check_output([ROOT/"node_modules/.bin/vultc","-jscode",p],text=True,timeout=30)
                self.assertIn("this.Circuit_route = function",code)
                self.assertIn("this.Circuit_route_ret_1",code)
    def test_witness_mutation(self):
        with self.assertRaises(ValueError):
            build(RECEIPT.read_bytes().replace(b'"pass":true',b'"pass":false'))
