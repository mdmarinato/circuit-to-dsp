"""Verify hierarchy identity without smoothing unsupported topology."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from circuit2vult.kicad import inspect_kicad_xml
from circuit2vult.kicad_hierarchy import inspect_hierarchy, audit_hierarchy_contact_coverage

XML = b'''<export version="E"><design>
<sheet name="/" tstamps="/"/><sheet name="/Voice/" tstamps="/12345678/"/>
<sheet name="/Voice/" tstamps="/12345679/"/>
</design><components>
<comp ref="R1"><sheetpath names="/Voice/" tstamps="/12345678/"/>
<units><unit name="A"><pins><pin num="1"/><pin num="2"/></pins></unit></units></comp>
<comp ref="R2"><sheetpath names="/Voice/" uuids="/12345679/"/>
<units><unit name="A"><pins><pin num="1"/><pin num="2"/></pins></unit></units></comp>
</components><nets>
<net code="1" name="GND"><node ref="R1" pin="1"/><node ref="R2" pin="1"/></net>
<net code="2" name="/Voice/sense"><node ref="R1" pin="2"/></net>
<net code="3" name="/Voice/sense"><node ref="R2" pin="2"/></net>
</nets></export>'''


class HierarchyInspectionTests(unittest.TestCase):
    def test_keeps_instance_ids_and_declared_net_codes(self):
        out = inspect_hierarchy(XML)
        self.assertEqual(out["scope"], "hierarchical_topology_only")
        self.assertEqual([x["id"] for x in out["sheets"]], ["/", "/12345678/", "/12345679/"])
        self.assertEqual(out["pin_contacts"], 4)
        self.assertEqual(out["repeated_net_name_groups"], 1)
        self.assertEqual([x["cross_instance"] for x in out["nets"]], [True, False, False])
        self.assertEqual([x["code"] for x in out["nets"]], ["1", "2", "3"])
        self.assertNotEqual(out["nets"][1]["contacts"][0]["sheet_id"],
                            out["nets"][2]["contacts"][0]["sheet_id"])
        self.assertFalse({"netlist", "model", "wav", "source", "vult"} & out.keys())
        with self.assertRaisesRegex(ValueError, "single-sheet"):
            inspect_kicad_xml(XML)

    def test_coverage_counts_missing_declared_contact_without_inference(self):
        full = audit_hierarchy_contact_coverage(XML)
        self.assertEqual((full["declared_contact_count"], full["observed_contact_count"]), (4, 4))
        self.assertTrue(full["all_declared_contacts_represented"])
        self.assertFalse(full["source_certified"])
        # Keep all three nets populated but omit one of the shared ground contacts.
        partial = audit_hierarchy_contact_coverage(XML.replace(b'<node ref="R2" pin="1"/>', b""))
        self.assertEqual((partial["declared_contact_count"], partial["observed_contact_count"]), (4, 3))
        self.assertEqual(partial["absent_declared_contacts"], [{"ref": "R2", "pin": "1"}])
        self.assertFalse(partial["all_declared_contacts_represented"])
        self.assertFalse(partial["source_certified"])
        self.assertEqual(partial["physical_fidelity"], "not_run")
        with self.assertRaises(ValueError):
            audit_hierarchy_contact_coverage(XML.replace(b'<node ref="R2" pin="1"/>', b'<node ref="R2" pin="9"/>'))

    def test_refuses_ambiguous_or_unbound_topology(self):
        for raw in (
            XML.replace(b'tstamps="/12345679/"', b'tstamps="/12345678/"', 1),
            XML.replace(b'tstamps="/12345679/"', b'tstamps="/ab123456/12345679/"'),
            XML.replace(b'<comp ref="R2">', b'<comp ref="R1">'),
            XML.replace(b'<net code="3"', b'<net code="2"'),
            XML.replace(b'<node ref="R2" pin="1"/>', b'<node ref="R8" pin="1"/>'),
            XML.replace(b'<node ref="R2" pin="1"/>', b'<node ref="R2" pin="9"/>'),
            XML.replace(b'<node ref="R2" pin="2"/>', b'<node ref="R2" pin="1"/>'),
            XML.replace(b'uuids="/12345679/"', b'uuids="/12345670/"'),
            XML.replace(b'uuids="/12345679/"', b'uuids="/12345679/" tstamps="/12345678/"'),
            XML.replace(b'<pin num="2"/>', b"", 1),
            b'<!DOCTYPE test [<!ENTITY dummy "unused">]>' + XML,
        ):
            self.assertNotEqual(raw, XML)
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                inspect_hierarchy(raw)

    def test_pinless_stock_mounting_hole_only(self):
        hole = (b'<comp ref="H1"><libsource lib="Mechanical" part="MountingHole"/>'
                b'<sheetpath names="/" tstamps="/"/><units><unit name="A"><pins/>'
                b'</unit></units></comp>')
        entry = b'<libpart lib="Mechanical" part="MountingHole"/>'
        library = b'<libparts>' + entry + b'</libparts>'
        original = XML.replace(b"</components>", hole + b"</components>" + library)
        report = inspect_hierarchy(original)
        self.assertEqual((report["components"], report["pin_contacts"]), (3, 4))
        for raw in (
            original.replace(library, b""),
            original.replace(library, library.replace(entry, entry * 2)),
            original.replace(b"MountingHole", b"MountingHole_Pad"),
            original.replace(entry, entry[:-2] + b'><pins><pin num="1"/></pins></libpart>'),
            original.replace(b'<pins/>', b'<pins><pin num=""/></pins>'),
            original.replace(b'<node ref="R2" pin="1"/>', b'<node ref="H1" pin="1"/>'),
        ):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                inspect_hierarchy(raw)

    def test_exact_excluded_pinless_power_cable_is_not_a_contact(self):
        cable = (b'<comp ref="A1"><value>Cable_Eurorack_10</value>'
                 b'<footprint>-lmp-misc:NoFootprint</footprint>'
                 b'<property name="exclude_from_board"/>'
                 b'<libsource lib="-lmp-synth" part="Cable_Eurorack_10"/>'
                 b'<sheetpath names="/" tstamps="/"/><units><unit name="A"><pins/>'
                 b'</unit></units></comp>')
        entry = (b'<libpart lib="-lmp-synth" part="Cable_Eurorack_10">'
                 b'<fields><field name="Footprint">-lmp-misc:NoFootprint</field></fields></libpart>')
        library = b'<libparts>' + entry + b'</libparts>'
        original = XML.replace(b"</components>", cable + b"</components>" + library)
        report = audit_hierarchy_contact_coverage(original)
        self.assertEqual(report["components"], 3)
        self.assertEqual(report["observed_contact_count"], 4)
        self.assertEqual(report["pinless_component_refs"], ["A1"])
        self.assertFalse(report["source_certified"])
        for raw in (
            original.replace(b'<property name="exclude_from_board"/>', b''),
            original.replace(library, b""),
            original.replace(library, library.replace(entry, entry * 2)),
            original.replace(b'Cable_Eurorack_10', b'SomeOtherPinlessSymbol'),
            original.replace(b'<footprint>-lmp-misc:NoFootprint</footprint>', b'<footprint>Pad</footprint>'),
            original.replace(entry, entry.replace(b'</libpart>', b'<pins><pin num="1"/></pins></libpart>')),
            original.replace(b'<node ref="R2" pin="1"/>', b'<node ref="A1" pin="1"/>'),
        ):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                inspect_hierarchy(raw)

    def test_empty_hierarchy_preserves_the_old_recovery(self):
        head = XML[:XML.index(b"<components>")]
        raw = head + b"<components/><nets/></export>"
        with self.assertRaisesRegex(ValueError, "Expected populated"):
            inspect_hierarchy(raw)
        with self.assertRaisesRegex(ValueError, "matching symbol libraries"):
            inspect_kicad_xml(raw)

    def test_cli_only_writes_topology_to_stdout(self):
        with TemporaryDirectory() as tmp:
            source = Path(tmp) / "test.xml"
            source.write_bytes(XML)
            report = json.loads(subprocess.check_output(
                [sys.executable, "-m", "circuit2vult.kicad_hierarchy", str(source)], timeout=5))
            self.assertEqual(report["components"], 2)
            coverage = json.loads(subprocess.check_output(
                [sys.executable, "-m", "circuit2vult.kicad_hierarchy", str(source),
                 "--contact-coverage"], timeout=5))
            self.assertEqual(coverage["declared_contact_count"], 4)
            self.assertFalse(coverage["source_certified"])
            self.assertEqual(list(Path(tmp).iterdir()), [source])
