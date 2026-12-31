"""Revision comparison must not turn unmatched original contacts into a certificate."""
from unittest import TestCase
from xml.etree import ElementTree as ET
from pathlib import Path
from circuit2dsp.native_revision import compare_native_revisions

ROOT=Path(__file__).resolve().parents[1]
FIXTURE=ROOT/"fixtures/len-popp/attenuator-contacts.xml"


class NativeRevisionComparisonTest(TestCase):
    def test_identical_declared_facts_never_certify_hardware_or_source(self):
        original=FIXTURE.read_bytes()
        result=compare_native_revisions(original,original)
        self.assertEqual(result["status"],"same_declared_facts")
        self.assertFalse(result["source_certified"])
        self.assertEqual(result["physical_fidelity"],"not_run")

    def test_renamed_net_not_same_identity_or_partition_change(self):
        original=FIXTURE.read_bytes()
        node=ET.fromstring(original)
        node.find("nets/net").set("name","renamed")
        result=compare_native_revisions(original,ET.tostring(node))
        self.assertEqual(result["status"],"different")
        self.assertEqual(result["difference_counts"]["renamed_unchanged_partitions"],1)
        self.assertEqual(result["difference_counts"]["removed_net_partitions"],0)
        self.assertEqual(result["difference_counts"]["added_net_partitions"],0)

    def test_component_value_contact_and_partition_changes(self):
        original=FIXTURE.read_bytes()
        node=ET.fromstring(original)
        node.find("components/comp[@ref='R3']/value").text="2K2"
        # Move one contact to another populated net; all pin identities remain.
        groups=node.findall("nets/net")
        source=next(g for g in groups if any(p.get("ref")=="R3" and p.get("pin")=="1" for p in g))
        contact=next(p for p in source if p.get("ref")=="R3" and p.get("pin")=="1")
        source.remove(contact)
        other=next(g for g in groups if g is not source and len(g)>1)
        contact.set("pintype","other")
        other.append(contact)
        result=compare_native_revisions(original,ET.tostring(node))
        self.assertEqual(result["difference_counts"]["component_field_changes"],1)
        self.assertEqual(result["difference_counts"]["contact_field_changes"],1)
        self.assertEqual(result["difference_counts"]["removed_net_partitions"],2)
        self.assertEqual(result["difference_counts"]["added_net_partitions"],2)
        self.assertFalse(result["source_certified"])
        other.append(ET.fromstring(ET.tostring(contact)))
        with self.assertRaises(ValueError):
            compare_native_revisions(original,ET.tostring(node))

    def test_registered_bent_receipts_preserve_observed_disagreements(self):
        import json
        receipts = ROOT / "database/source-revision-audits"
        for name, published, fresh, partitions, annotation in [
            ("apc", (8,9,28), (13,14,41), (3,8), True),
            ("baby", (49,42,118), (48,42,116), (2,2), False),
        ]:
            with self.subTest(name=name):
                r=json.loads((receipts/f"bent-{name}-180.json").read_text())
                self.assertEqual(r["status"],"different")
                self.assertFalse(r["source_certified"])
                self.assertEqual(r["physical_fidelity"],"not_run")
                self.assertEqual(r["annotation_warning"],annotation)
                for side,counts in [("published",published),("fresh",fresh)]:
                    self.assertEqual(tuple(r[side][k] for k in ("components","nets","pin_contacts")),counts)
                self.assertEqual(tuple(r["difference_counts"][k] for k in ("removed_net_partitions","added_net_partitions")),partitions)
                self.assertEqual(r["source_revision"]["commit"],"d500381fbee2cdaac9698c79c65a488d2021faf1")
