"""Static ordered series evidence binds graph, branch units and exact source."""
from copy import deepcopy
from pathlib import Path
import shutil
import unittest

from scripts import check_mna_series_variants as prior
from scripts import check_mna_ordered_series as study
from scripts.verify_mna_ordered_series_receipt import verify,verify_row

ROOT=Path(__file__).resolve().parents[1]


class SeriesReceiptScope(unittest.TestCase):
    def test_missing_population_and_original_guard(self):
        with self.assertRaises(ValueError):
            verify({"cases":[]},profile="frozen")
        case,order,guard=prior.population()[-1]
        row=study.evaluate(case,order,guard)
        self.assertEqual(verify_row(case,order,guard,row,profile="frozen"),(None,"guarded"))
        row["status"]="passed"
        with self.assertRaises(ValueError):
            verify_row(case,order,guard,row,profile="frozen")


@unittest.skipUnless((ROOT/"node_modules/.bin/vultc").is_file() and shutil.which("node") and shutil.which("c++"),
                     "Pinned Vult, Node and C++ required")
class RealSeriesReceipt(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case,cls.order,cls.guard=prior.population()[0]
        cls.row=study.evaluate(cls.case,cls.order,cls.guard)

    def test_actual_observations_and_mutations(self):
        flags,status=verify_row(self.case,self.order,self.guard,self.row,profile="frozen")
        self.assertEqual(status,"passed")
        self.assertEqual(len(flags),3)
        for mutate in (
            lambda r:r.update(input_sha256="0"*64),
            lambda r:r["probes"]["node:out"]["forms"]["ordered"].update(source_sha256="0"*64),
            lambda r:r["probes"]["node:out"]["forms"]["ordered"]["js_reference"].update(right_sha256="0"*64),
            lambda r:r["probes"]["node:out"]["forms"]["ordered"]["float32_floor"].update(right=.1),
            lambda r:r["probes"]["node:out"]["forms"]["ordered"].update(native_terminal=1.),
            lambda r:r["probes"]["node:out"]["forms"]["ordered"].update(native_passed=False),
        ):
            row=deepcopy(self.row);mutate(row)
            with self.assertRaises(ValueError):
                verify_row(self.case,self.order,self.guard,row,profile="frozen")
