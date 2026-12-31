import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from scripts.export_scoped_bus_driver import select,export,digest,ASSETS
from scripts.build_scoped_bus_driver_sources import CASES,OUT_PROBES

class ExportScopedBusDriverTests(TestCase):
    def test_all_exact_choices_and_invalid_boundary(self):
        for config in CASES:
            p,h,rows=select(*config);self.assertEqual(len(rows),24)
            self.assertEqual(digest(h.encode()),p["original_identity"]["harness_sha256"])
        for config in [(18,(True,True),True,0),(12,(1,1),True,0),(12,(True,True),1,0),(12,(True,True),True,1),(12,(True,),True,0)]:
            with self.assertRaises(ValueError):select(*config)
    def test_actual_native_export_and_preserved_refusals(self):
        with TemporaryDirectory() as tmp:
            out=Path(tmp)/"out";args=(12,(True,True),False,1000)
            m=export(*args,out);self.assertEqual(m,json.loads((out/"manifest.json").read_text()))
            self.assertEqual(m["output_observations"],list(OUT_PROBES));self.assertFalse(m["switch_closed"])
            for key in ("actual_power_qualified","bus_interaction_qualified","gate_threshold_qualified","whole_circuit_DSP_qualified"):
                self.assertFalse(m[key])
            self.assertEqual(m["physical_fidelity"],"not_run");self.assertEqual(set(m["files"]),set(ASSETS))
            for path,sha in m["files"].items():self.assertEqual(digest((out/path).read_bytes()),sha)
            with patch("scripts.export_scoped_bus_driver.qualify",side_effect=ValueError("gate")):
                with self.assertRaises(ValueError):export(*args,Path(tmp)/"refused")
            self.assertFalse((Path(tmp)/"refused").exists())
