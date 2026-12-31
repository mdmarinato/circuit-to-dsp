import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
import numpy as np
from scripts.export_scoped_adder import select,export,verified_receipt,RECEIPTS,digest
from scripts.check_len_adder_host import native_render,N
ROOT=Path(__file__).resolve().parents[1]


class ScopedAdderExportTests(TestCase):
    def test_exact_six_input_scope_and_unqualified_boundaries(self):
        for rail in (12,15):
            for b in ((470,5600,100000),(4700,220000,82000),(47000,47000,6800)):
                src,host,identity,rows=select(rail,b)
                self.assertEqual(len(rows),48)
                self.assertEqual(digest(src.encode()),identity["source_sha256"])
                self.assertEqual(digest(host.encode()),identity["harness_sha256"])
        for rail,b in ((18,(470,5600,100000)),(12,(471,5600,100000)),(12,(470.,5600,100000))):
            with self.assertRaisesRegex(ValueError,"exact qualified"):select(rail,b)

    def test_receipt_tamper_refused_before_any_publish(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp);d=root/"database/source-revision-audits";d.mkdir(parents=True)
            for name in RECEIPTS:(d/name).write_bytes((ROOT/"database/source-revision-audits"/name).read_bytes())
            name="len-adder-boundary-host-224.json";p=d/name;p.write_bytes(p.read_bytes()+b" ")
            with self.assertRaisesRegex(ValueError,"receipt differs"):select(12,(470,5600,100000),root)

    def test_export_actual_host_all_six_basis_and_wire_latency(self):
        with TemporaryDirectory() as tmp:
            out=Path(tmp)/"bundle";manifest=export(12,(470,5600,100000),out)
            self.assertEqual(json.loads((out/"manifest.json").read_text()),manifest)
            self.assertEqual((manifest["inputs"],manifest["outputs"],manifest["latency_samples"]),(6,2,64))
            self.assertFalse(manifest["whole_circuit_DSP_qualified"])
            self.assertFalse(manifest["plugin_qualified"])
            for name,sha in manifest["files"].items():self.assertEqual(digest((out/name).read_bytes()),sha)
            for d in range(6):
                x=np.zeros((N,6));x[0,d]=1.
                y=native_render(out/"host",x);wire=native_render(out/"host",x,wire=True)
                self.assertTrue(np.array_equal(y,native_render(out/"host",x)))
                self.assertTrue(np.all(y[:,1-d//3]==0))
                self.assertGreater(np.max(abs(y[:,d//3])),.01)
                self.assertEqual(int(np.argmax(abs(wire[:,d//3]))),64)
            with self.assertRaisesRegex(ValueError,"new destination"):export(12,(470,5600,100000),out)
            self.assertEqual(json.loads((out/"manifest.json").read_text()),manifest)
            invalid=Path(tmp)/"not-published"
            with patch("scripts.export_scoped_adder.native_executable",side_effect=ValueError("forced compile refusal")):
                with self.assertRaisesRegex(ValueError,"forced compile refusal"):export(12,(470,5600,100000),invalid)
            self.assertFalse(invalid.exists())
