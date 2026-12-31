"""A passing conversion is distinct from verified original-source completeness."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from circuit2vult.automatic import convert

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "fixtures/kicad/rc.kicad_sch"
CONTACTS = ROOT / "fixtures/kicad/complete-rc-contacts.xml"


class CompleteSourceExportTest(TestCase):
    def test_unpinned_input_can_be_modeled_but_not_certified(self):
        source = ROOT / "examples/rc_low_pass.cir"
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            reference = root / "reference.cir"
            reference.write_text(source.read_text())
            normal = convert(source,root/"normal",reference=reference)
            self.assertEqual(normal["status"],"passed")
            self.assertEqual(normal["reference"]["status"],"matched")
            receipt = normal["source_completeness"]
            self.assertEqual(receipt["status"],"unverified")
            self.assertEqual(receipt["physical_fidelity"],"not_run")
            strict = root/"strict"
            with self.assertRaisesRegex(ValueError,"Complete original source graph is not certified"):
                convert(source,strict,reference=reference,require_complete_source=True)
            self.assertFalse(strict.exists())
            cli = subprocess.run([sys.executable,ROOT/"circuit2vult/circuit2vult.py",source,
                                  "--out",strict,"--require-complete-source"],
                                 capture_output=True,text=True,timeout=30)
            self.assertEqual(cli.returncode,1)
            self.assertEqual(json.loads(cli.stdout)["status"],"unverified")
            self.assertFalse(strict.exists())

    def test_pinned_native_receipt_and_mismatched_export_refusal(self):
        # Reproduce exact pinned source using a separately contracted XML
        # snapshot; verify against the actual source bytes, not filename.
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            data = CONTACTS.read_bytes()
            with patch("circuit2vult.automatic.export_xml",return_value=data) as exporter:
                report = convert(FIXTURE,root/"passed",require_complete_source=True)
                exporter.assert_called_once_with(FIXTURE.read_bytes())
            coverage = report["source_completeness"]
            self.assertEqual(coverage["status"],"source_graph_verified")
            self.assertEqual(coverage["source_kind"],"authored-ideal")
            self.assertEqual((coverage["source_components"],coverage["source_contacts"]),(2,4))
            self.assertEqual(coverage["physical_fidelity"],"not_run")
            self.assertEqual(coverage["projected_netlist_sha256"],report["measurement"]["netlist_sha256"])
            altered = data.replace(b"<value>10k</value>",b"<value>20k</value>")
            self.assertNotEqual(altered,data)
            with patch("circuit2vult.automatic.export_xml",return_value=altered):
                with self.assertRaises(ValueError):
                    convert(FIXTURE,root/"wrong",require_complete_source=True)
            self.assertFalse((root/"wrong").exists())
            changed_source = root/"same-looking.kicad_sch"
            changed_source.write_bytes(FIXTURE.read_bytes()+b"\n")
            with patch("circuit2vult.automatic.export_xml",return_value=data):
                with self.assertRaisesRegex(ValueError,"not certified"):
                    convert(changed_source,root/"changed",require_complete_source=True)
            self.assertFalse((root/"changed").exists())

    def test_contact_xml_without_original_identity_is_not_a_certificate(self):
        # Even the exact matching full contact witness is not the original
        # source CAD asset. Loading this XML must not promote source identity.
        source = ROOT/"fixtures/len-popp/attenuator-contacts.xml"
        with TemporaryDirectory() as tmp:
            path = Path(tmp)/"strict"
            opts = dict(attenuator_input="J1",output_load_ohms=100000)
            matched = convert(source,Path(tmp)/"normal",**opts)
            self.assertEqual(matched["status"],"passed")
            self.assertEqual(matched["source_completeness"]["status"],"unverified")
            self.assertEqual(len(matched["native_attenuator"]["contacts"]),12)
            with self.assertRaisesRegex(ValueError,"not certified"):
                convert(source,path,require_complete_source=True,**opts)
            self.assertFalse(path.exists())

    def test_actual_native_source_strict_mode(self):
        if not shutil.which("kicad-cli"):
            self.skipTest("KiCad absent; actual original export not executed.")
        with TemporaryDirectory() as tmp:
            report=convert(FIXTURE,Path(tmp)/"strict",require_complete_source=True)
            self.assertEqual(report["status"],"passed")
            self.assertEqual(report["source_completeness"]["status"],"source_graph_verified")
