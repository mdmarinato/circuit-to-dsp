"""Exact dual Envelope2 source/firmware intake, no hardware execution claim."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_envelope2_intake import ROOT,HASHES,GIT_HASHES,REVISION


class LenEnvelope2IntakeTests(TestCase):
    def test_pinned_native_and_firmware_intake_refusals(self):
        raw=(ROOT/"database/source-revision-audits/len-envelope2-intake-450.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(), "ecdd2182eac091005fd4e7d611deb4ca260917630831cccd262a7fdea9d44e90")
        r=json.loads(raw)
        self.assertEqual(r["source_sha256"],HASHES)
        self.assertEqual(r["source_git_blob_sha1"],GIT_HASHES)
        self.assertEqual(r["source_revision"],REVISION)
        self.assertEqual(r["native_dependencies"]["reachable_file_count"],3)
        a=r["literal_unique_contact_inventory"]
        self.assertEqual((a["components"],a["nets"],a["contacts"]),(69,53,228))
        self.assertEqual(a["declared_missing_from_xml"],[])
        self.assertEqual(a["observed_without_unit_declaration"],[])
        self.assertEqual(r["strict_schematic"]["status"],"refused")
        self.assertEqual(r["strict_board"]["status"],"refused")
        pads=r["anonymous_board_pads"]["inventory"]
        self.assertEqual(sum(v["type"]=="np_thru_hole" for v in pads),4)
        self.assertEqual(sum(v["type"]=="thru_hole" for v in pads),16)
        self.assertTrue(r["firmware"]["firmware_license_notice_observed"])
        self.assertFalse(r["firmware"]["firmware_compiled"])
        self.assertFalse(r["firmware"]["hardware_emulated"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
