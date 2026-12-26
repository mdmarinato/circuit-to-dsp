"""Use only authored synthetic cards to test inventory boundaries."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scripts.check_ca72_vco_dependencies import PIN, inventory, run

CARDS = """
.model qglobal npn(is=1e-15)
.subckt inner a b c
.model di d(is=1e-15)
d1 a b di
.ends inner
.subckt outer in out vss bulk
xamp in out vss inner
q1 out in vss bulk qglobal
r1 out vss {rload} tc1={tempco}
.ends outer
"""


class Ca72DependencyTests(unittest.TestCase):
    def test_retains_bulk_thermal_and_local_scope(self):
        result = inventory({"synthetic.lib": CARDS})
        outer = result["subcircuits"]["outer"]
        self.assertEqual(outer["subcircuits"], {"inner": 1})
        self.assertEqual(outer["four_terminal_bjt"][0]["bulk"], "bulk")
        self.assertEqual(outer["thermal_rows"], ["r1"])
        self.assertEqual(result["subcircuits"]["inner"]["local_models"], ["di"])

    def test_refuses_pin_loss_missing_model_and_directives(self):
        for changed in (
            CARDS.replace("out vss inner", "out inner"),
            CARDS.replace("qglobal\nr1", "absent\nr1"),
            CARDS.replace(".ends outer", "d2 out vss di\n.ends outer"),
            ".include helper.lib\n" + CARDS,
        ):
            with self.subTest(changed=changed), self.assertRaises(ValueError):
                inventory({"synthetic.lib": changed})

    def test_does_not_parse_a_changed_source(self):
        with TemporaryDirectory() as path:
            directory = Path(path)
            (directory / next(iter(PIN))).write_text(CARDS)
            with self.assertRaisesRegex(ValueError, "hash mismatch"):
                run(directory)
