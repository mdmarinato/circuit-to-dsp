"""Inspect available declarations without implying a simulator can resolve them."""

from hashlib import sha256
import unittest

from circuit2dsp.ltspice_asc_inventory import inventory

DRAWING = (
    "Version 4\r\nSHEET 1 880 680\r\n"
    "SYMBOL library\\gain cell 48 96 R0\r\nSYMATTR InstName X1\r\n"
    "SYMATTR Prefix X\r\nSYMATTR Value GainCell\r\n"
    "TEXT 10 20 Left 2 !.SUBCKT gaincell a b\\n.include ../private.lib\\n.ENDS\r\n"
    "TEXT 0 0 Left 2 ;.SUBCKT not_a_declaration a b\r\n"
    "TEXT 0 10 Left 2 ;10 µF\r\n"
).encode("cp1252")


class LtspiceInventoryTest(unittest.TestCase):
    def test_source_and_metadata_stay_separate_from_connectivity(self):
        r = inventory(DRAWING)
        self.assertEqual(r["encoding"], "Windows-1252 fallback")
        self.assertEqual(r["source_sha256"], sha256(DRAWING).hexdigest())
        self.assertEqual(r["symbol_counts"], {"library\\gain cell": 1})
        self.assertEqual(r["explicit_x_instances"][0]["unique_name_matches"], ["gaincell"])
        self.assertEqual(r["embedded_subcircuit_declarations"], [
            {"name": "gaincell", "line": 7, "text_line": 1, "declared_port_count": 2},
        ])
        self.assertEqual(r["external_file_reference_directives"], [
            {"directive": "include", "line": 7, "text_line": 2},
        ])
        self.assertNotIn("private.lib", repr(r))
        for key in ("symbol_definitions_loaded", "model_libraries_loaded", "connectivity_verified",
                    "simulation_executed", "export_ready"):
            self.assertIs(r[key], False)

    def test_unknown_and_duplicate_declarations_are_not_marked_as_unique(self):
        duplicate = DRAWING.replace(b"\\n.ENDS", b"\\n.ENDS\\n.SUBCKT GainCell a b\\n.ENDS")
        explicit = inventory(duplicate)["explicit_x_instances"][0]
        self.assertEqual(explicit["unique_name_matches"], [])
        self.assertEqual(explicit["duplicate_name_matches"], ["gaincell"])
        omitted = inventory(DRAWING.replace(b"SYMATTR Value GainCell\r\n", b""))
        self.assertEqual(omitted["explicit_x_instances"][0]["literal_candidates"], {})

    def test_malformed_input_is_refused_without_guessing(self):
        for raw in (b"* not ASC\n.end", DRAWING.replace(b"R0", b"R45"),
                    DRAWING.replace(b"SYMATTR Prefix X", b"SYMATTR Prefix X\r\nSYMATTR prefix R"),
                    DRAWING.replace(b"Version 4", b"Version 4\x00"),
                    DRAWING.replace(b";10 ", b";10 \x1d")):
            with self.subTest(raw=raw[:60]), self.assertRaises(ValueError):
                inventory(raw)
