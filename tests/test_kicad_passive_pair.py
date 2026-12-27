"""Pin-incidence comparison fails closed without running the SPICE deck."""

import unittest

from scripts.check_kicad_passive_pair import compare
from test_kicad_import import RC

DECK = b".title KiCad schematic\nR1 /IN /OUT 10k\nC1 /OUT GND 100n\n.end\n"
LADDER = RC.replace(b"</components>",
    b'<comp ref="R2"><value>1M</value><libsource part="R"/></comp></components>'
).replace(b'<node ref="R1" pin="2" pintype="passive"/>',
    b'<node ref="R2" pin="2" pintype="passive"/>'
).replace(b"</nets>", b'<net name="Net-(R2-Pad1)"><node ref="R2" pin="1" pintype="passive"/>'
          b'<node ref="R1" pin="2" pintype="passive"/></net></nets>')
LADDER_SPICE = DECK.replace(b"R1 /IN /OUT 10k",
    b"R1 Net-_R2-Pad1_ /IN 10k\nR2 Net-_R2-Pad1_ /OUT 1Meg")


class PassivePairTests(unittest.TestCase):
    def test_renamed_internal_net_matches_by_incidence_not_text(self):
        report = compare(LADDER, LADDER_SPICE)
        self.assertEqual(report["status"], "matched")
        self.assertIn({"xml_net": "Net-(R2-Pad1)", "spice_net": "Net-_R2-Pad1_"},
                      report["unique_net_spelling_pairs"])
        self.assertEqual(compare(RC, DECK.replace(b"100n", b"1e-7"))["status"], "matched")

    def test_value_semantics_and_changed_net_are_distinct(self):
        milli = compare(LADDER, LADDER_SPICE.replace(b"1Meg", b"1M"))
        self.assertEqual(milli["status"], "different")
        self.assertEqual(milli["value_differences"][0]["reference"], "R2")
        self.assertEqual(milli["net_incidence_differences"], [])
        different = compare(LADDER, LADDER_SPICE.replace(b"R2 Net-_R2-Pad1_ /OUT", b"R2 Net-_R2-Pad1_ GND"))
        self.assertEqual(different["status"], "different")
        self.assertEqual(different["value_differences"], [])
        self.assertTrue(different["net_incidence_differences"])

    def test_missing_part_is_a_difference_not_an_inference_of_why(self):
        result = compare(RC, DECK.replace(b"C1 /OUT GND 100n\n", b""))
        self.assertEqual(result["status"], "different")
        self.assertEqual(result["xml_only"], ["C1"])

    def test_unsupported_input_cannot_strip_model_or_directive(self):
        for extra in (b".include example.lib", b".control", b".ac lin 1 10 10",
                      b"Q1 out in 0 model", b"R2 in out 1k\x0b", b"R1 /IN /OUT 10k"):
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                compare(RC, DECK.replace(b".end", extra + b"\n.end"))
        with self.assertRaisesRegex(ValueError, "case-folded"):
            compare(RC, DECK.replace(b"C1 /OUT", b"C1 /out"))
