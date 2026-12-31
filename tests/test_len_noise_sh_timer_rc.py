"""Timing components are observed, not a fabricated ICM7556 model."""
from hashlib import sha256
import json,math
from unittest import TestCase
from scripts.check_len_noise_sh_timer_rc import ROOT,ideal,deck

class LenNoiseSHTimerRCTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-noise-sh-timer-rc-547.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"045485f2dfde25df6550e831957440fa4e3ffc0d8c14f058be4da2abe0d63409")
        r=json.loads(raw);self.assertEqual((r["observations"],r["passes"]),(14,14))
        self.assertLess(max(x["relative_error"]for x in r["rows"]),2.4e-8)
        self.assertGreater(r["double_R20_discharge_time_difference_s"],.0048)
        self.assertEqual(r["direct_pdf_download_HTTP_status"],403)
        self.assertFalse(r["exact_datasheet_byte_hash_available"])
        self.assertFalse(r["actual_timer_device_and_switching_qualified"]);self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_closed_form_and_forced_states(self):
        self.assertAlmostEqual(ideal("charge",0),math.log(2)*6200*4.7e-6)
        self.assertAlmostEqual(ideal("discharge",1000000),ideal("discharge",0))
        self.assertAlmostEqual(ideal("monostable",None),math.log(3)*82000*1e-6)
        d,i,t=deck("charge",0,12);self.assertEqual((i,t),(4.,8.));self.assertNotIn("Vdischarge",d)
        d,i,t=deck("discharge",0,12);self.assertEqual((i,t),(8.,4.));self.assertIn("Vdischarge discharge 0 0",d)
        self.assertEqual(d.replace("R20 discharge timing 1500","R20 discharge timing 3000"),deck("discharge",0,12,True)[0])
