import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_audiout_topology import JACKS,POTS,AMPLIFIERS,POWER,SIGNAL,MATE
ROOT=Path(__file__).resolve().parents[1]


class AudioutTopologyTests(TestCase):
    def test_complete_literal_contacts_no_substitute(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-audiout-topology-283.json").read_text())
        ledger={v["ref"]:v for v in r["ledger"]}
        self.assertEqual(len(ledger),58)
        self.assertEqual(sum(len(v["contacts"]) for v in ledger.values()),199)
        expected=JACKS|POTS|AMPLIFIERS|{"J8":POWER}
        expected.update({n:{"1":a,"2":b} for n,(_,a,b) in SIGNAL.items()})
        for k in ("J6","J7"):expected[k]=MATE|{"5":f"unconnected-({k}-Pin_5-Pad5)"}
        self.assertEqual({k:v["contacts"] for k,v in ledger.items()},expected)
        self.assertEqual(ledger["U4"]["manufacturer_part"],"LM4808MX/NOPB")
        self.assertEqual(ledger["U2"]["manufacturer_part"],"TL072BCP")
        self.assertEqual(ledger["U3"]["manufacturer_part"],"TL074BCN")
        self.assertEqual(r["pot_tracks"],4)
        self.assertEqual(r["connected_mating_pin_pairs"],17)
        self.assertFalse(r["pot_taper_verified"])
        self.assertEqual(len(r["negative_controls"]),6)
        self.assertTrue(all(x["refused"] for x in r["negative_controls"]))
        self.assertFalse(r["source_certified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
