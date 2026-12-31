"""Exact DigiLFO literal graph, not original CAD certification."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_digilfo_wire_graph import ROOT

class LenDigiLFOWireGraphTest(TestCase):
    def test_exact_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-digilfo-wire-graph-565.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"8e351bf8bc43afe18e91655268295469b61bf9ff4900f75b156712c7b0d93da0")
        r=json.loads(raw);g=r["graph"]
        self.assertEqual(sum(s["wire_segments"]for s in g["sheets"]),287)
        self.assertEqual(sum(s["junctions"]for s in g["sheets"]),49)
        self.assertEqual(sum(len(s["unsplit_crossings"])for s in g["sheets"]),75)
        self.assertEqual(g["partition_counts"],{"connected_or_named":65,"explicit_no_connect":20})
        self.assertEqual(sum(len(p["pins"])for p in g["pin_partitions"]),279)
        self.assertEqual(g["wire_only_partitions"],0);self.assertEqual(g["unmarked_single_pins"],[])
        self.assertEqual(g["repeated_package_pin_partition_conflicts"],[])
        self.assertEqual(g["unannotated_stamp_identities"],[["#PWR?","610DB018"],["#PWR?","610DB031"],["C?","610DAFA9"],["C?","610DB012"],["J?","610DB006"]])
        self.assertFalse(r["unannotated_C_symbols_renamed"]);self.assertFalse(r["original_CAD_export_qualified"]);self.assertFalse(r["whole_circuit_DSP_qualified"])
