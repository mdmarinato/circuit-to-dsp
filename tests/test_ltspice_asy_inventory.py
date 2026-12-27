"""Keep symbol order, arity, and resolved circuit evidence separate."""

import unittest

from circuit2dsp.ltspice_asc_inventory import inventory
from circuit2dsp.ltspice_asy_inventory import compare_symbols, inventory_symbol

DRAWING = b"""Version 4
SHEET 1 88 68
SYMBOL unit 48 96 R0
SYMATTR InstName X1
SYMATTR Prefix X
SYMATTR Value TwoPort
TEXT 0 0 Left 2 !.subckt TwoPort I O gain=1\n
"""
ASY = b"""Version 4
SymbolType CELL
SYMATTR SpiceModel two.sub
PIN -16 0 LEFT 8
PINATTR PinName OUT
PINATTR SpiceOrder 2
PIN 16 0 RIGHT 8
PINATTR SpiceOrder 1
"""
PINLESS = b"""Version 4
SymbolType BLOCK
LINE Normal 0 0 16 16
"""


class LtspiceAsyInventoryTest(unittest.TestCase):
    def test_explicit_symbol_arity_is_not_connectivity_or_binding(self):
        r = compare_symbols(inventory(DRAWING), {"unit": ASY})
        unit = r["supplied"]["unit"]
        self.assertEqual([p["label"] for p in unit["pins_in_spice_order"]], [None, "OUT"])
        self.assertTrue(unit["spice_model_attribute_looks_like_file"])
        self.assertTrue(unit["embedded_name_arity"]["TwoPort"]["pin_count_matches"])
        self.assertFalse(r["pin_connectivity_verified"])
        self.assertFalse(r["model_binding_verified"])

    def test_no_pins_and_wrong_number_of_pins_stay_distinct(self):
        self.assertEqual(inventory_symbol(PINLESS)["pin_count"], 0)
        wrong = compare_symbols(inventory(DRAWING.replace(b"I O gain", b"I O VCC gain")), {"unit": ASY})
        self.assertFalse(wrong["supplied"]["unit"]["embedded_name_arity"]["TwoPort"]["pin_count_matches"])
        with self.assertRaisesRegex(ValueError, "does not occur"):
            compare_symbols(inventory(DRAWING), {"other": ASY})

    def test_duplicate_or_missing_order_never_guesses(self):
        for bad in (ASY.replace(b"Order 2", b"Order 1"), ASY.replace(b"Order 2", b"Order 3"),
                    ASY.replace(b"PINATTR SpiceOrder 1", b"")):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                inventory_symbol(bad)
