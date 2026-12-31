from unittest import TestCase
from scripts.check_scoped_filter2_portability import bank,witness_bank,qualify,BASE,FACTOR
from scripts.check_native_polyphase_host import native_executable
class ScopedFilter2PortabilityTests(TestCase):
    def test_exact_two_witnesses(self):
        r=witness_bank()
        self.assertEqual(set(r),{.2,.8})
        for v in r.values():
            w=v["trace_witness"]
            self.assertEqual(len(w["basis_output_sha256"]),2)
            self.assertEqual(len(w["basis_wire_sha256"]),2)
            self.assertTrue(w["independent_basis_exact"])
            self.assertTrue(w["reset_exact"])
    def test_actual_native_selected_trace_and_fail_closed(self):
        b=bank();p=b["profiles"][0]
        with native_executable(p["source"],BASE*FACTOR,harness=b["harness"]) as (exe,identity):
            r=qualify(exe,identity,p)
            self.assertIn(r["mode"],("original_compiler_exact_witness","alternate_compiler_exact_witness"))
            changed=dict(identity,source_sha256="0"*64)
            with self.assertRaises(ValueError):qualify(exe,changed,p)
            with self.assertRaises(ValueError):qualify(exe,identity,b["profiles"][1])
