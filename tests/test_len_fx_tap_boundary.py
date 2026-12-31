"""Source D1 and author jumper are distinct conditional boundaries."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_fx_tap_boundary import ROOT,reference,deck

class LenFXTapBoundaryTest(TestCase):
    def test_exact_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-fx-tap-boundary-561.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"d4f935753791953514ab190f1c74f61e29f8ae2e5a020d6bdf6c180be09aca2d")
        r=json.loads(raw);self.assertEqual((r["cases"],r["passes"],r["guard_refusals"]),(24,16,8))
        self.assertEqual(r["original_D1_part"],"1N4148-T50R");self.assertEqual(r["original_SW2_part"],"D6RLBUF1 LFS")
        self.assertEqual(r["direct_datasheet_HTTP_status"],403)
        self.assertTrue(r["primary_web_ordering_code_BU_means_blue"])
        self.assertFalse(r["exact_installed_LED_color_and_jumper_verified"])
        self.assertFalse(r["actual_diode_LED_IV_qualified"]);self.assertFalse(r["actual_ABE_CTL5_drive_and_tap_logic_qualified"])
        self.assertGreater(r["wrong_R4_times_two_max_difference"],.00119)
    def test_conditional_guard_and_author_variant(self):
        self.assertAlmostEqual(reference(5,.6,2)[2],-.0024)
        self.assertAlmostEqual(reference(5,0,2)[2],-.003)
        with self.assertRaisesRegex(ValueError,"exceed"):reference(2.5,.6,2)
        self.assertEqual([x.replace("R4 ctl anode 1000","R4 ctl anode 2000")for x in deck(5,.6,2)],deck(5,.6,2,True))
