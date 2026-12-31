"""A successful XML export cannot substitute for verified original files."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from circuit2dsp.native_bundle import verify_native_bundle


class NativeBundleTest(TestCase):
    def test_missing_changed_and_linked_source_refused(self):
        with TemporaryDirectory() as d:
            root = Path(d)
            root_file = root / "main.kicad_sch"
            sub = root / "child.kicad_sch"
            root_file.write_bytes(b"main")
            sub.write_bytes(b"child")
            expected = {p.name: sha256(p.read_bytes()).hexdigest() for p in (root_file,sub)}
            r = verify_native_bundle(root,expected)
            self.assertEqual(r["verified_file_count"],2)
            self.assertFalse(r["source_certified"])
            sub.unlink()
            with self.assertRaisesRegex(ValueError,"Missing expected source file"):
                verify_native_bundle(root,expected)
            sub.write_bytes(b"modified")
            with self.assertRaisesRegex(ValueError,"Changed expected source file"):
                verify_native_bundle(root,expected)
            sub.unlink()
            sub.symlink_to(root_file)
            with self.assertRaisesRegex(ValueError,"Symlink"):
                verify_native_bundle(root,expected)
            with self.assertRaisesRegex(ValueError,"Invalid source inventory entry"):
                verify_native_bundle(root,{"../main.kicad_sch":expected[root_file.name]})

    def test_registered_hierarchy_omission_is_not_promoted(self):
        import json
        p = Path(__file__).resolve().parents[1] / "database/source-revision-audits/eddy-maximus-181.json"
        receipt = json.loads(p.read_text())
        self.assertEqual(receipt["full_inventory"]["verified_file_count"],4)
        whole=receipt["full_export"]
        missing=receipt["omitted_source_control"]
        self.assertEqual(missing["export_return_code"],0)
        self.assertFalse(missing["export_messages_present"])
        self.assertIn("Missing expected source",missing["inventory_refusal"])
        for r, components, pins in [(whole,114,366),(missing["coverage"],106,306)]:
            self.assertEqual((r["sheet_count"],r["net_count"]),(4,89))
            self.assertEqual((r["components"],r["observed_contact_count"]),(components,pins))
            self.assertTrue(r["all_declared_contacts_represented"])
            self.assertFalse(r["source_certified"])

    def test_export_is_after_verification_and_uses_verified_snapshot(self):
        from unittest.mock import patch
        from subprocess import CompletedProcess
        from scripts.check_native_hierarchy_bundle import export_verified_hierarchy
        from tests.test_kicad_hierarchy import XML
        with TemporaryDirectory() as d:
            root=Path(d)
            main=root/"main.kicad_sch"
            child=root/"child.kicad_sch"
            main_bytes=b'(kicad_sch (sheet (property "Sheetfile" "child.kicad_sch")) (sheet (property "Sheetfile" "child.kicad_sch")))'
            child_bytes=b'(kicad_sch)'
            main.write_bytes(main_bytes)
            child.write_bytes(child_bytes)
            expected={p.name:sha256(p.read_bytes()).hexdigest() for p in (main,child)}
            def fake_cad(args, **kwargs):
                stage=Path(kwargs["cwd"])
                self.assertNotEqual(stage,root)
                self.assertEqual((stage/main.name).read_bytes(),main_bytes)
                self.assertEqual((stage/child.name).read_bytes(),child_bytes)
                self.assertFalse((stage/"extra.kicad_sch").exists())
                (stage/"export.xml").write_bytes(XML)
                return CompletedProcess(args,0,b"",b"")
            (root/"extra.kicad_sch").write_bytes(b"unreviewed")
            with patch("scripts.check_native_hierarchy_bundle.subprocess.run",side_effect=fake_cad) as cad:
                result=export_verified_hierarchy(root,expected,main.name)
                self.assertEqual(result["coverage"]["observed_contact_count"],4)
                self.assertFalse(result["source_certified"])
                cad.assert_called_once()
                self.assertEqual(result["native_dependencies"]["declared_sheet_instances"],3)
                with self.assertRaisesRegex(ValueError,"Referenced child missing from reviewed inventory"):
                    export_verified_hierarchy(root,{main.name:expected[main.name]},main.name)
                cad.assert_called_once()
                child.unlink()
                with self.assertRaisesRegex(ValueError,"Missing expected source"):
                    export_verified_hierarchy(root,expected,main.name)
                cad.assert_called_once()

    def test_three_independent_child_omissions_remain_blocked(self):
        import json
        path=Path(__file__).resolve().parents[1]/"database/source-revision-audits/bleepsound-183.json"
        r=json.loads(path.read_text())
        self.assertEqual(r["full"]["coverage"]["observed_contact_count"],375)
        self.assertFalse(r["full"]["source_certified"])
        for case, expected in zip(r["omitted_child_controls"], [(111,86,313,22),(98,68,286,26),(105,72,301,12)]):
            self.assertEqual((case["export_exit"],case["guard_exit"]),(0,1))
            self.assertIn("Missing expected source file",case["guard_message"])
            c=case["coverage"]
            self.assertEqual((c["components"],c["net_count"],c["observed_contact_count"],len(c["absent_declared_contacts"])),expected)
            self.assertFalse(c["source_certified"])
