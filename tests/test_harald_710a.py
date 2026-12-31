"""Whole two-bus ideal source coverage without asserting physical measurements."""
import json
from pathlib import Path
from unittest import TestCase
from circuit2dsp.harald_710a import audit_source_pdf, ideal_multiple_source, SOURCE_SHA256
from scripts.check_harald_710a import external_loads, measure, SOURCE_OHMS

ROOT=Path(__file__).resolve().parents[1]


class Harald710ATests(TestCase):
    def test_source_digest_and_explicit_boundaries(self):
        with self.assertRaisesRegex(ValueError,"pinned"):
            audit_source_pdf(b"not the original")
        for drivers, source, loads in (
            ((1,2),SOURCE_OHMS,external_loads((1,2))),
            ((0,6),SOURCE_OHMS,external_loads((1,6))),
            ((1,6),(0,220),external_loads((1,6))),
            ((1,6),SOURCE_OHMS,(10000,)*10),
        ):
            with self.subTest(drivers=drivers),self.assertRaises(ValueError):
                ideal_multiple_source(drivers,source,loads)

    def test_two_crossed_driver_cases_through_both_compilers(self):
        result=measure([(1,10),(5,6)])
        self.assertEqual((result["AC_reference_values"],result["JS_values"],result["native_values"]),(120,260,260))
        self.assertLess(result["max_JS_error_v"],1e-7)
        self.assertLess(result["max_native_error_v"],1e-7)
        self.assertGreater(result["wrong_route_error_v"],.01)
        self.assertEqual(result["physical_fidelity"],"not_run")

    def test_actual_receipt_preserves_all_numbered_contacts(self):
        r=json.loads((ROOT/"database/source-revision-audits/harald-710a-186.json").read_text())
        g=r["graph"]; m=r["ideal_DSP"]
        self.assertEqual(g["source_sha256"],SOURCE_SHA256)
        connected={p for group in g["connected_groups"] for p in group}
        no_connects=set(g["explicit_no_connects"])
        self.assertEqual(len(connected),20)
        self.assertEqual(len(no_connects),10)
        self.assertFalse(connected & no_connects)
        self.assertEqual(connected | no_connects,{f"Con_{i}.{p}" for i in range(1,11) for p in (1,2,3)})
        self.assertFalse(g["native_cad_verified"])
        self.assertEqual((m["driver_pairs"],m["AC_reference_values"],m["JS_values"],m["native_values"]),(25,1500,3250,3250))
        self.assertEqual(m["physical_fidelity"],"not_run")
