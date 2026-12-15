"""Check the supported subset of passive CircuitJS drawings."""
import unittest

from circuit2dsp.circuitjs import passive_lines
from circuit2dsp.converter import analyze_netlist

FILTER = """$ 1 5e-6 10 50 5 50
170 0 0 -10 0 3 10 1000 5 0.1
O 40 0 60 0 0
g 40 20 40 30 0
r 0 0 20 0 0 4.7E3
c 40 0 40 20 0 47e-9 0
w 40 0 30 0 0
w 20 0 30 0 0
"""


class CircuitJSTests(unittest.TestCase):
    def test_wire_union_and_si_values(self):
        rows = passive_lines(FILTER).splitlines()
        self.assertEqual(rows[4:6], ["r1 in out 4700", "c1 out 0 0.000000047"])
        self.assertEqual(analyze_netlist(FILTER.encode())["source"],
                         analyze_netlist(b"R1 in out 4700\nC1 out 0 0.000000047")["source"])

    def test_reject_ambiguous_or_lossy_conversion(self):
        for source in (FILTER + "g 40 20 40 30 0", FILTER + "w 0 0 40 0 0",
                       FILTER + "d 0 0 40 20 0", FILTER.replace("47e-9 0", "47e-9 1"),
                       FILTER.replace("4.7E3", "NaN"), FILTER.replace("4.7E3", "1e100000"),
                       FILTER.replace("w 20 0", "w 21 0")):
            with self.subTest(source=source), self.assertRaises(ValueError):
                passive_lines(source)
