import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from scripts.export_scoped_attenuverter import select,export,digest,ASSETS
from scripts.build_scoped_attenuverter_sources import CASES

class ExportScopedAttenuverterTests(TestCase):
    def test_all_exact_profiles_select_and_arbitrary_boundaries_refuse(self):
        for rail,mask,fractions in CASES:
            p,host,rows=select(rail,mask,fractions);self.assertEqual(len(rows),8)
            self.assertEqual(p["rail_v"],rail)
            self.assertEqual(digest(host.encode()),p["original_identity"]["harness_sha256"])
        for key in [(18,(True,True,True),(.1,.9)),(12,(1,1,1),(.1,.9)),(12,(True,True,True),(.2,.8)),
                    (12,(True,True),(.1,.9)),(12,(True,True,True),(float("nan"),.9))]:
            with self.assertRaises(ValueError):select(*key)

    def test_actual_export_qualified_native_assets_and_normalled_output(self):
        with TemporaryDirectory() as tmp:
            dest=Path(tmp)/"new";args=(12,(True,True,False),(.1,.9))
            m=export(*args,dest)
            self.assertEqual(json.loads((dest/"manifest.json").read_text()),m)
            self.assertEqual(set(m["files"]),set(ASSETS))
            for name,sha in m["files"].items():self.assertEqual(digest((dest/name).read_bytes()),sha)
            self.assertEqual(m["external_output_load_ohm"],[None,100000]);self.assertTrue(m["AC_deviation_only"])
            self.assertFalse(m["DC_offset_qualified"]);self.assertFalse(m["whole_circuit_DSP_qualified"])
            self.assertEqual(m["physical_fidelity"],"not_run")
            with self.assertRaises(ValueError):export(*args,dest)
            blocked=Path(tmp)/"blocked"
            with patch("scripts.export_scoped_attenuverter.qualify",side_effect=ValueError("gate")):
                with self.assertRaises(ValueError):export(*args,blocked)
            self.assertFalse(blocked.exists())
