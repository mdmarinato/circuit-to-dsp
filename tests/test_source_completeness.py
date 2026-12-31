"""Complete-source admission and independent pin/connection negative controls."""
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from xml.etree import ElementTree as ET

from circuit2dsp.circuit_catalog import load_record, studio_records, VALIDATION_GATES
from circuit2dsp.source_completeness import record_completeness, verify_len_popp_topology
from scripts.check_complete_attenuator_source import qualify_original, qualify_xml

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "fixtures/len-popp/attenuator-contacts.xml"


class SourceCompletenessTest(TestCase):
    def test_catalog_complete_is_evidence_bound_not_a_status_claim(self):
        entries = studio_records()
        complete = [row for row in entries if row["source_completeness"] == "source_graph_verified"]
        self.assertEqual({row["id"] for row in complete}, {"len-popp-attenuator","rc-low-pass","rc-high-pass","rlc-low-pass","sallen-key","diode-clipper","diode-bridge-arm","rc-ladder","rlc-band-pass","rlc-high-pass","variable-rc"})
        self.assertTrue(all(row["status"] == "reference" for row in complete))
        for row in entries:
            self.assertNotEqual(row["status"], "validated")
        record = load_record("len-popp-attenuator")
        self.assertEqual(record_completeness(record, ROOT), "source_graph_verified")
        for mutate in (
                lambda r: r["source_revision"].update(sha256="0"*64),
                lambda r: r["source_completeness"].update(contact_fixture_sha256="0"*64),
                lambda r: r["source_completeness"].update(profile="unrecognized"),
                lambda r: r["studio"].update(netlist=r["studio"]["netlist"].replace("1200", "2200")),
                lambda r: r["studio"].update(netlist=r["studio"]["netlist"].replace("r3 pad 0 1200\n", "")),
                lambda r: r["studio"].update(netlist=r["studio"]["netlist"].replace("r2 pad out", "r2 out pad"))):
            bad = deepcopy(record)
            mutate(bad)
            with self.assertRaises(ValueError):
                record_completeness(bad, ROOT)
        for key in ("bmc037-follower", "bmc067-inverter", "bmc068-negative", "bmc074-positive"):
            self.assertEqual(record_completeness(load_record(key), ROOT), "partial")

    def test_validation_status_cannot_promote_partial_or_unsupported_gates(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            for name in ("bmc067-inverter", "len-popp-attenuator"):
                candidate = load_record(name)
                candidate["example"]["status"] = "validated"
                candidate["validation"] = {gate: {"status": "passed", "evidence": "missing-file.json"}
                                           for gate in VALIDATION_GATES}
                if name == "bmc067-inverter":
                    # Even real repository links cannot make a scoped source complete.
                    for gate in VALIDATION_GATES:
                        candidate["validation"][gate]["evidence"] = "docs/source-completeness.md"
                place = root / name
                place.mkdir()
                (place / "record.json").write_text(json.dumps(candidate))
            with patch("circuit2dsp.circuit_catalog.RECORDS", root):
                self.assertEqual(studio_records(), [])

    def test_pin_contract_rejects_deleted_swapped_extra_and_changed_values(self):
        data = FIXTURE.read_bytes()
        evidence = verify_len_popp_topology(data)
        self.assertEqual(len(evidence["contacts"]), 12)
        for change in (
                lambda t: t.find("components").remove(t.find("components/comp[@ref='R3']")),
                lambda t: t.find("nets/net[@name='GND']").remove(t.find("nets/net[@name='GND']/node[@ref='J2']")),
                lambda t: t.find("nets/net[@name='GND']/node[@ref='J2']").set("pin", "T"),
                lambda t: t.find("components/comp[@ref='R3']/value").__setattr__("text", "2K2"),
                lambda t: t.find("nets/net[@name='unconnected-(J1-PadTN)']/node").set("pintype", "passive"),
                lambda t: ET.SubElement(t.find("nets/net[@name='GND']"), "node", ref="R1", pin="1", pintype="passive")):
            node = ET.fromstring(data)
            change(node)
            with self.assertRaises(ValueError):
                verify_len_popp_topology(ET.tostring(node))
        # A reversed two-resistor pin order is electrically identical, but not
        # identical to the source pin map. The exact source gate must catch it.
        node = ET.fromstring(data)
        for contact in node.findall("nets/net/node[@ref='R1']"):
            contact.set("pin", "2" if contact.get("pin") == "1" else "1")
        with self.assertRaises(ValueError):
            verify_len_popp_topology(ET.tostring(node))

    def test_full_fixture_through_native_converter_and_independent_reference(self):
        receipt = qualify_xml(FIXTURE.read_bytes())
        self.assertEqual((receipt["components"], receipt["contacts"], receipt["explicit_no_connects"]), (5,12,2))
        self.assertEqual(len(receipt["runs"]), 6)
        self.assertTrue(all(row["max_sample_error_v"] < 1e-8 for row in receipt["runs"]))
        with TemporaryDirectory() as directory:
            wrong_source = Path(directory) / "wrong.kicad_sch"
            wrong_source.write_text("(kicad_sch)")
            with patch("scripts.check_complete_attenuator_source.export_xml", side_effect=AssertionError("no unpinned CAD export")):
                with self.assertRaisesRegex(ValueError, "pinned source"):
                    qualify_original(wrong_source)
