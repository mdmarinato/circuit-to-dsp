"""Test the exact scope of the offline CGDO transform without external data."""
from unittest.mock import patch
import unittest

from scripts.check_xyce_4049_cgdo_ablation import derived_deck

# Small synthetic lexical stub, not the external circuit or model.
STUB = ["Stub", ".MODEL A PMOS (LEVEL=1", "+ CGSO=777N CGDO=182N CGBO=222N)",
        ".MODEL B NMOS (LEVEL=1", "+ CGSO=555N CGDO=130N CGBO=111N)", ".end"]


class CGDOAblationTest(unittest.TestCase):
    def test_unverified_source_never_reaches_a_transformed_deck(self):
        for variant in ("nominal", "cgdo_zero", "cgdo_double"):
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                derived_deck(b".end", variant=variant, uic=True)

    def test_only_named_cgdo_coefficients_change(self):
        with patch("scripts.check_xyce_4049_cgdo_ablation.adapted", return_value=STUB):
            self.assertEqual(derived_deck(b"stub", variant="nominal", uic=False), STUB)
            for variant, (p,n) in {"cgdo_zero": ("0.00000000e+00", "0.00000000e+00"),
                                   "cgdo_double": ("3.64000000e-07", "2.60000000e-07")}.items():
                changed = derived_deck(b"stub", variant=variant, uic=False)
                expected = STUB.copy()
                expected[2] = expected[2].replace("CGDO=182N", f"CGDO={p}")
                expected[4] = expected[4].replace("CGDO=130N", f"CGDO={n}")
                self.assertEqual(changed, expected)

    def test_missing_or_duplicate_edits_refuse(self):
        for corpus in (STUB[:4], [*STUB[:3], STUB[2], *STUB[3:]]):
            with patch("scripts.check_xyce_4049_cgdo_ablation.adapted", return_value=corpus):
                with self.assertRaisesRegex(ValueError, "Pinned CGDO"):
                    derived_deck(b"stub", variant="cgdo_double", uic=True)
