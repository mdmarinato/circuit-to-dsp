"""Original literal pin map and firmware timing declarations, not AVR execution."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_envelope2_topology import ROOT


class LenEnvelope2TopologyTests(TestCase):
    def test_exact_component_contact_population_and_firmware_pin_map(self):
        raw=(ROOT/"database/source-revision-audits/len-envelope2-topology-454.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(), "370b58e2bc02654ee475164003706d50558a576d6adf32451e8a8d9e6510821d")
        r=json.loads(raw);parts={v["ref"]:v for v in r["ledger"]}
        self.assertEqual(len(parts),69)
        self.assertEqual(sum(len(v["contacts"]) for v in parts.values()),228)
        self.assertEqual(r["mating_contact_pairs"],19)
        self.assertEqual(r["gate_normals"],{"J1.TN":"IN-GATE-BUS","J3.TN":"IN-GATE-1"})
        f=r["firmware"]
        self.assertEqual(f["conditional_compare_interrupt_rate_hz"],20000)
        self.assertEqual(f["dac_channel_to_output"],{"B":"OUT-1","A":"OUT-2"})
        self.assertTrue(f["dac_outputs_before_increment"])
        self.assertFalse(f["actual_AVR_timer_measured"])
        self.assertEqual(len(f["hardware_value_code_review_required"]),6)
        self.assertFalse(f["installed_parts_verified"])
        self.assertEqual(len(r["negative_controls"]),6)
        self.assertTrue(all(v["refused"] for v in r["negative_controls"]))
        self.assertFalse(r["whole_circuit_DSP_qualified"])
