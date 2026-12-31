from unittest import TestCase
from unittest.mock import patch
from scripts.check_scoped_bus_driver_portability import source_bank,witness_bank,qualify,BASE,FACTOR
from scripts.check_native_polyphase_host import native_executable
class BusDriverPortabilityTests(TestCase):
    def test_exact_32_profile_receipt(self):
        rows=witness_bank();self.assertEqual(len(rows),32)
        for v in rows.values():
            w=v["trace_witness"];self.assertEqual(w["frames"],2048);self.assertTrue(w["reset_exact"] and w["terminal_relation_exact"])
            self.assertEqual(len(w["basis_output_sha256"]),2);self.assertEqual(len(w["basis_wire_sha256"]),2)
            for h in w["basis_output_sha256"]+w["basis_wire_sha256"]+[w["dyadic_input_sha256"],w["dyadic_output_sha256"]]:
                self.assertRegex(h,r"^[a-f0-9]{64}$")
    def test_actual_compiled_closed_profile_and_fail_closed(self):
        bank=source_bank();p=next(v for v in bank["profiles"] if v["jack_patched"]==[True,True] and v["switch_closed"] and v["rail_v"]==12)
        with native_executable(p["source"],BASE*FACTOR,harness=bank["harness"]) as (exe,actual):
            info=qualify(exe,actual,p)
            self.assertIn(info["mode"],("original_compiler_exact_witness","alternate_compiler_exact_witness"))
            with self.assertRaises(ValueError):qualify(exe,{**actual,"generated_cpp_sha256":"0"*64},p)
            with patch("scripts.check_scoped_bus_driver_portability.capture",return_value={}):
                with self.assertRaisesRegex(ValueError,"trace differs"):qualify(exe,actual,p)
