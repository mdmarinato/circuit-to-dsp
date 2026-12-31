import json
from pathlib import Path
from unittest import TestCase
from circuit2vult.kicad_hierarchy import inspect_pinned_reviewed_hierarchy,_pinned_export_fingerprint,_PINNED_PINLESS_EXPORTS
ROOT=Path(__file__).resolve().parents[1]
class PinnedReviewedHierarchyTests(TestCase):
    def test_exact_native_receipts_and_default_refusal(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-pinned-reviewed-hierarchy-386.json").read_text())
        for x in r["rows"]:
            c=x["coverage"];name,refs=_PINNED_PINLESS_EXPORTS[c["normalized_export_sha256"]]
            self.assertEqual(name,x["source"]);self.assertEqual(sorted(refs),c["reviewed_pinless_refs"])
            self.assertEqual(c["declared_contact_count"],c["observed_contact_count"])
            self.assertTrue(c["all_declared_contacts_represented"])
            self.assertTrue(x["all_component_instances_retained"])
            self.assertTrue(x["volatile_path_date_only_accepted"])
            self.assertEqual(x["default_refusal"],"Missing or duplicate declared unit pins.")
            self.assertEqual(len(x["mutations"]),4)
            self.assertTrue(all(m["refused"] for m in x["mutations"]))
            self.assertFalse(c["source_certified"])
        self.assertFalse(r["default_gate_changed"]);self.assertFalse(r["source_certified"])
    def test_unknown_or_modified_export_is_never_allowlisted(self):
        raw=b'<export version="E"><design><source>x</source><date>d</date><tool>t</tool></design></export>'
        self.assertEqual(_pinned_export_fingerprint(raw),_pinned_export_fingerprint(raw.replace(b'>x<',b'>y<')))
        self.assertNotEqual(_pinned_export_fingerprint(raw),_pinned_export_fingerprint(raw.replace(b'>t<',b'>q<')))
        with self.assertRaisesRegex(ValueError,"Not an exact pinned reviewed"):
            inspect_pinned_reviewed_hierarchy(raw)
        with self.assertRaisesRegex(ValueError,"volatile"):
            inspect_pinned_reviewed_hierarchy(raw.replace(b'<source>x</source>',b'<source><extra/></source>'))
