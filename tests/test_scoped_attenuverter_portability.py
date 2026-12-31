from unittest import TestCase
from unittest.mock import patch
from scripts.check_scoped_attenuverter_portability import source_bank,witness_bank,qualify,BASE,FACTOR,measure
from scripts.build_scoped_attenuverter_sources import profile_key
from scripts.check_native_polyphase_host import native_executable

class ScopedAttenuverterPortabilityTests(TestCase):
    def test_exact_48_profile_receipt(self):
        rows=witness_bank()
        self.assertEqual(len(rows),48)
        for v in rows.values():
            w=v["trace_witness"]
            self.assertEqual(w["frames"],2048);self.assertTrue(w["reset_exact"])
            self.assertEqual(len(w["basis_output_sha256"]),2);self.assertEqual(len(w["basis_wire_sha256"]),2)
            for h in w["basis_output_sha256"]+w["basis_wire_sha256"]+[w["dyadic_input_sha256"],w["dyadic_output_sha256"]]:
                self.assertRegex(h,r"^[a-f0-9]{64}$")

    def test_actual_compiled_active_profile_and_fail_closed_identity(self):
        bank=source_bank();p=next(v for v in bank["profiles"] if v["mask"]==[True,True,False] and v["rail_v"]==12)
        with native_executable(p["source"],BASE*FACTOR,harness=bank["harness"]) as (exe,actual):
            report=qualify(exe,actual,p)
            self.assertIn(report["mode"],("original_compiler_exact_witness","alternate_compiler_exact_witness"))
            self.assertEqual(report["actual_compiler"],actual["compiler"])
            changed={**actual,"generated_cpp_sha256":"0"*64}
            with self.assertRaises(ValueError):qualify(exe,changed,p)
            with patch("scripts.check_scoped_attenuverter_portability.capture",return_value={}):
                with self.assertRaisesRegex(ValueError,"compiled trace differs"):qualify(exe,actual,p)
