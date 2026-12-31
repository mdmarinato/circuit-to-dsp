"""Opt-in bounded text inputs are refused before costly recognition or parsing."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from circuit2dsp.kicad_spice import TITLE
from circuit2vult.automatic import convert
from scripts.check_mna_cli_bundle_corpus import population,expected_scope_refusal

ROOT=Path(__file__).resolve().parents[1]


class BoundedInputTests(unittest.TestCase):
    def test_all_frozen_cli_population_selections_are_preserved(self):
        rows=population()
        self.assertEqual(len(rows),51)
        self.assertEqual(len({(r[0],r[2]) for r in rows}),51)
        for profile,count in (("rc",4),("rlc",5),("rlc-kernel",3)):
            self.assertEqual(sum(row[2]==profile and row[3] for row in rows),count)

    def test_scope_refusal_not_tool_error_and_profiles_differ(self):
        self.assertTrue(expected_scope_refusal("rc","Audit requires a bounded R/C graph: required parts."))
        self.assertFalse(expected_scope_refusal("rc","ngspice not installed"))
        self.assertFalse(expected_scope_refusal("rlc","Audit requires a bounded R/C graph: required parts."))
        self.assertTrue(expected_scope_refusal("rlc","RLC audit requires 1–2 storage elements"))
        self.assertFalse(expected_scope_refusal("rlc","Use a single series path from IN to ground that passes through OUT."))
        self.assertTrue(expected_scope_refusal("rlc-kernel","Use a single series path from IN to ground that passes through OUT."))

    def test_bound_and_nontext_formats_refuse_before_recognition(self):
        for options in ({"mna_audit":True},{"mna_audit_rlc":True},{"mna_kernel_rlc":True},
                        {"signed_sallen_key":True},{"sallen_two_word":"direct"}):
            with self.subTest(options=options),TemporaryDirectory() as tmp:
                root=Path(tmp);out=root/"out"
                files=(("large.cir",b" "*65537,"64 KiB"),
                       ("drawing.pdf",b"not a netlist","plain text netlists"),
                       ("scan.png",b"not a scan","plain text netlists"),
                       ("native.kicad_sch",b"not a schematic","plain text netlists"),
                       ("kicad.cir",TITLE.encode()+b"\nR1 in out 1k\n.end\n","plain text netlists"))
                with patch("circuit2vult.automatic.read_graph") as read:
                    for name,content,reason in files:
                        p=root/name;p.write_bytes(content)
                        with self.assertRaisesRegex(ValueError,reason):
                            convert(p,out,**options)
                    read.assert_not_called()
                self.assertFalse(out.exists())

    def test_bounded_read_never_uses_unlimited_read_bytes(self):
        with TemporaryDirectory() as tmp:
            p=Path(tmp)/"input.cir";p.write_bytes(b" "*65537)
            with patch.object(Path,"read_bytes",side_effect=AssertionError("unbounded read")):
                with self.assertRaisesRegex(ValueError,"64 KiB"):
                    convert(p,Path(tmp)/"out",mna_audit=True)

    def test_ordinary_path_still_reaches_existing_recognizer(self):
        # No default behavior change; only opted-in bound checks run.
        with TemporaryDirectory() as tmp,patch("circuit2vult.automatic.read_graph",side_effect=ValueError("recognizer reached")) as read:
            p=Path(tmp)/"drawing.pdf";p.write_bytes(b"owned fixture placeholder")
            with self.assertRaisesRegex(ValueError,"recognizer reached"):
                convert(p,Path(tmp)/"out")
            read.assert_called_once()
