"""Exact source firmware-to-DAC and three analog output lane identity."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_len_digilfo_analog_topology import ROOT

class LenDigiLFOAnalogTopologyTest(TestCase):
    def test_exact_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-digilfo-analog-topology-573.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"4d8050e51cb072bc00c76a91d9b6e7a7810d4d7114144a88364249798602bb30")
        r=json.loads(raw);self.assertEqual((r["source_partition_count"],r["source_pin_declarations"]),(85,279))
        self.assertEqual(len(r["critical_partition_witnesses"]),35)
        self.assertEqual([(x["firmware_lane"],x["dac_source_pin"],x["amp_output"],x["conditional_panel_jack"])for x in r["output_lanes"]],
                         [(1,"U3.8","U5.14","J6"),(2,"U3.6","U5.7","J7"),(3,"U4.8","U5.8","J8")])
        self.assertEqual(r["firmware_select_and_latch_source_pins"],{"CS1":"U2.15","CS2":"U2.16","LDAC":"U2.14"})
        self.assertFalse(r["actual_external_panel_mating_verified"]);self.assertFalse(r["actual_ADC_DAC_voltage_qualified"])
        self.assertFalse(r["original_source_renumbered"])
