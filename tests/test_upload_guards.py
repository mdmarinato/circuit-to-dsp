"""Bound candidate selection and enforce a single KiCad XML policy."""
import unittest

from circuit2vult.kicad import parse_kicad_xml
from circuit2vult.kicad_drive import drive_kicad_artifacts
from circuit2vult.kicad_timer_pair import timer_pair_kicad_artifacts
from circuit2vult.memory_upload import is_leveler_candidate
from circuit2vult.timer_pair import is_timer_pair


class UploadGuards(unittest.TestCase):
    def test_kicad_policy_applies_with_precomputed_topology(self):
        xml = b'<!DOCTYPE export [<!ENTITY label "test">]><export>&label;</export>'
        with self.assertRaisesRegex(ValueError, "DTD"):
            parse_kicad_xml(xml)
        for reader in (drive_kicad_artifacts, timer_pair_kicad_artifacts):
            with self.subTest(reader=reader), self.assertRaisesRegex(ValueError, "DTD"):
                reader(xml, topology={})

    def test_long_non_candidates(self):
        self.assertFalse(is_leveler_candidate(b"b0" + b"\t" * 65536))
        self.assertFalse(is_timer_pair(b"x" + b"!" * 65536))
        self.assertFalse(is_timer_pair(b"x1 c2d_astable" + b"\t" * 65536 + b"unknown"))

    def test_candidate_boundaries(self):
        self.assertTrue(is_timer_pair(b"X1 a b C2D_ASTABLE ; note\r\n"))
        self.assertFalse(is_timer_pair(b"X1 a b ; C2D_ASTABLE"))
        self.assertTrue(is_leveler_candidate(b"B1 out 0 V=exp(-1*V(a)-2*V(b))"))
        self.assertFalse(is_leveler_candidate(b"B1 out 0 V=exp(-1*V(a))"))
