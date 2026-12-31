import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_bus_driver_intake import HASHES,pinned,REVISION

ROOT=Path(__file__).resolve().parents[1]

class BusDriverIntakeTests(TestCase):
    def test_actual_declared_contacts_and_renamed_partition(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-bus-driver-intake-244.json").read_text())
        self.assertEqual(r["source_sha256"],HASHES)
        self.assertEqual(r["source_revision"],REVISION)
        self.assertEqual(r["native_dependencies"]["reachable_file_count"],1)
        self.assertEqual(r["cad_export_diagnostic"],"")
        self.assertEqual(r["annotation"]["unresolved_reference_properties"],[])
        x=r["review_XML"]
        self.assertEqual((x["components"],x["nets"],x["contacts"],x["declared_unit_contacts"]),(24,22,84,84))
        self.assertEqual(x["declared_missing_from_xml"],[])
        self.assertEqual(x["observed_without_unit_declaration"],[])
        self.assertEqual(x["explicitly_excluded_refs"],["A1"])
        b=r["board_comparison"]
        self.assertEqual(b["pcb_numbered_pad_identities"],84)
        self.assertTrue(b["connectivity_partition_match"])
        self.assertFalse(b["declared_facts_match"])
        self.assertEqual(len(b["differences"]["changed_net_labels"]),7)
        self.assertEqual(len(b["partition_differences"]["renamed_unchanged_partitions"]),5)
        self.assertEqual(b["padless_board_footprints"],["G2","G4"])
        self.assertFalse(b["copper_continuity_verified"])
        self.assertFalse(r["source_certified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        self.assertEqual(r["physical_fidelity"],"not_run")
        with self.assertRaises(ValueError):pinned(ROOT)

    def test_actual_drc_refusals_preserve_unconnected_items(self):
        d=json.loads((ROOT/"database/source-revision-audits/len-bus-driver-drc-244.json").read_text())
        self.assertEqual(d["source_sha256"],{k:v for k,v in HASHES.items() if k!="README.md"})
        self.assertEqual(d["exit_code"],5)
        g=d["groups"]
        self.assertEqual([g[k]["count"] for k in ("violations","unconnected_items","schematic_parity")],[67,9,32])
        self.assertEqual(g["unconnected_items"]["types"],[{"type":"unconnected_items","severity":"error","count":9}])
        self.assertFalse(d["copper_certified"])
        self.assertEqual(d["physical_fidelity"],"not_run")
