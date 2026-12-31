"""Logical pad assignments cannot be mistaken for copper or hardware checks."""
import json
from pathlib import Path
from unittest import TestCase

from circuit2dsp.native_pcb_pair import compare_schematic_pcb, pcb_inventory

XML=b'''<export version="E"><design><sheet/></design><components>
<comp ref="R1"><value>10K</value><units><unit><pins><pin num="1"/><pin num="2"/></pins></unit></units></comp>
<comp ref="A1"><value>Cable</value><property name="exclude_from_board"/></comp>
</components><nets>
<net code="1" name="IN"><node ref="R1" pin="1"/></net>
<net code="2" name="GND"><node ref="R1" pin="2"/></net>
</nets></export>'''
PCB=b'''(kicad_pcb (net 0 "") (net 1 "IN") (net 2 "GND")
(footprint "Resistor" (fp_text reference "R1") (fp_text value "10K")
(pad "1" thru_hole (net 1 "IN")) (pad "2" thru_hole (net 2 "GND")))
(footprint "Graphic" (fp_text reference "G1") (fp_text value "Graphic")))'''


class NativePCBPairTest(TestCase):
    def test_exact_assignments_not_copper(self):
        r=compare_schematic_pcb(XML,PCB)
        self.assertTrue(r["declared_facts_match"])
        self.assertFalse(r["copper_continuity_verified"])
        self.assertFalse(r["source_certified"])
        self.assertEqual(r["explicitly_excluded_schematic_refs"],["A1"])
        self.assertEqual(r["padless_board_footprints"],["G1"])

    def test_changed_pad_value_missing_and_unverified_schematic_pins(self):
        r=compare_schematic_pcb(XML,PCB.replace(b'(pad "1" thru_hole (net 1 "IN"))',b'(pad "1" thru_hole (net 2 "GND"))'))
        self.assertFalse(r["declared_facts_match"])
        self.assertEqual(r["differences"]["changed_net_labels"][0]["contact"],["R1","1"])
        r=compare_schematic_pcb(XML,PCB.replace(b'"10K"',b'"20K"'))
        self.assertFalse(r["declared_facts_match"])
        self.assertEqual(r["differences"]["value_changes"][0]["ref"],"R1")
        r=compare_schematic_pcb(XML,PCB.replace(b'(pad "1" thru_hole (net 1 "IN"))',b''))
        self.assertEqual(r["differences"]["schematic_contacts_without_pads"],[["R1","1"]])
        r=compare_schematic_pcb(XML.replace(b'<pin num="1"/>',b''),PCB)
        self.assertFalse(r["declared_facts_match"])
        self.assertEqual(r["differences"]["schematic_contacts_without_explicit_unit_declarations"],[["R1","1"]])

    def test_net_label_rename_does_not_hide_connectivity_change(self):
        renamed=compare_schematic_pcb(XML,PCB.replace(b'"IN"',b'"INPUT"'))
        self.assertFalse(renamed["declared_facts_match"])
        self.assertTrue(renamed["connectivity_partition_match"])
        self.assertEqual(len(renamed["partition_differences"]["renamed_unchanged_partitions"]),1)
        joined=compare_schematic_pcb(XML,PCB.replace(b'(pad "1" thru_hole (net 1 "IN"))',
                                                    b'(pad "1" thru_hole (net 2 "GND"))'))
        self.assertFalse(joined["connectivity_partition_match"])
        self.assertFalse(joined["source_certified"])

    def test_conflicting_net_code_and_duplicate_pad(self):
        for mutation in (
            PCB.replace(b'(pad "1" thru_hole (net 1 "IN"))',b'(pad "1" thru_hole (net 2 "IN"))'),
            PCB.replace(b'(pad "1" thru_hole (net 1 "IN"))',b'(pad "1" thru_hole (net 1 "IN")) (pad "1" thru_hole (net 2 "GND"))'),
        ):
            with self.assertRaises(ValueError):
                pcb_inventory(mutation)

    def test_actual_pinned_buff_mult_comparison(self):
        r=json.loads((Path(__file__).resolve().parents[1]/"database/source-revision-audits/len-buff-mult-188.json").read_text())
        self.assertTrue(r["declared_facts_match"])
        self.assertEqual((r["schematic_components"],r["schematic_contacts"],r["pcb_numbered_pad_identities"]),(32,124,124))
        self.assertEqual(r["explicitly_excluded_schematic_refs"],["A1"])
        self.assertEqual(r["padless_board_footprints"],["G1","G2","G3","G4"])
        self.assertFalse(r["physical_fidelity"]=="passed")
        self.assertFalse(r["copper_continuity_verified"])
        self.assertEqual(r["controls"]["changed_net_labels"][0]["contact"],["J6","T"])
        self.assertEqual(r["controls"]["value_changes"][0]["ref"],"J6")
