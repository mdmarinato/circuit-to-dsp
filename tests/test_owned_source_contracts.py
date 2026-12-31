"""Full authored native-source proof and independent omission/pin/model negatives."""
from copy import deepcopy
from pathlib import Path
from unittest import TestCase
from xml.etree import ElementTree as ET

from circuit2dsp.circuit_catalog import load_record
from circuit2dsp.owned_source_contracts import OWNED, verify_owned_xml, verify_owned_record

ROOT = Path(__file__).resolve().parents[1]


class OwnedSourceContractsTest(TestCase):
    def test_each_owned_source_is_full_but_not_physical(self):
        for id,(stem,digest,values,nets) in OWNED.items():
            with self.subTest(id=id):
                record = load_record(id)
                self.assertEqual(verify_owned_record(record, ROOT), "source_graph_verified")
                self.assertEqual(record["example"]["status"], "reference")
                xml = (ROOT / record["source_completeness"]["contact_fixture"]).read_bytes()
                graph = verify_owned_xml(id, xml)
                self.assertEqual(len(graph["components"]), len(values))
                self.assertEqual(sum(len(c["pins"]) for c in graph["components"]),
                                 sum(len(p) for p in nets.values()))
                bad = deepcopy(record)
                bad["studio"]["netlist"] = "\n".join(bad["studio"]["netlist"].splitlines()[:-2] + [".end"])
                with self.assertRaises(ValueError):
                    verify_owned_record(bad, ROOT)

    def test_every_fixture_refuses_missing_contact_or_wrong_value(self):
        for id in OWNED:
            record = load_record(id)
            xml = (ROOT / record["source_completeness"]["contact_fixture"]).read_bytes()
            node = ET.fromstring(xml)
            first = node.find("nets/net")
            first.remove(first[0])
            with self.subTest(id=id,mutation="missing pin"),self.assertRaises(ValueError):
                verify_owned_xml(id, ET.tostring(node))
            node = ET.fromstring(xml)
            node.find("components/comp/value").text = "unverified"
            with self.subTest(id=id,mutation="wrong value"),self.assertRaises(ValueError):
                verify_owned_xml(id, ET.tostring(node))
            node = ET.fromstring(xml)
            # Reverse one component's numbered terminals across the entire
            # source net partition; even a passive invariant is not exact CAD.
            ref = node.find("components/comp").get("ref")
            for pin in node.findall(f"nets/net/node[@ref='{ref}']"):
                if pin.get("pin") in ("1","2"):
                    pin.set("pin","2" if pin.get("pin")=="1" else "1")
            with self.subTest(id=id,mutation="wrong numbered pins"),self.assertRaises(ValueError):
                verify_owned_xml(id, ET.tostring(node))
