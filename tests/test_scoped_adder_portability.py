from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
from scripts.export_scoped_adder import select,portability_profile,qualify_compiler,BASE,FACTOR
from scripts.check_native_polyphase_host import native_executable

ROOT=Path(__file__).resolve().parents[1]


class ScopedAdderPortabilityTests(TestCase):
    def test_frozen_source_and_exact_witness(self):
        b=(470,5600,100000)
        src,host,expected,_=select(12,b)
        row,h=portability_profile(12,b)
        self.assertEqual((src,host),(row["source"],h))
        with native_executable(src,BASE*FACTOR,harness=host) as (exe,actual):
            q=qualify_compiler(exe,actual,expected,12,b)
            self.assertEqual(q["exact_trace_witness"],row["exact_trace_witness"])
            self.assertEqual(q["actual_compiler"],actual["compiler"])
            # Simulate a distinct compiler label only; still execute the real
            # local witness. This tests the branch, not actual alternate tools.
            altered=actual|{"compiler":"test-alternate-compiler-label"}
            q=qualify_compiler(exe,altered,expected,12,b)
            self.assertEqual(q["mode"],"alternate_compiler_exact_witness")
            with self.assertRaisesRegex(ValueError,"identity differs"):
                qualify_compiler(exe,actual|{"harness_sha256":"0"*64},expected,12,b)
            with patch("scripts.check_scoped_adder_portability.capture",return_value={"reset_exact":False}):
                with self.assertRaisesRegex(ValueError,"trace differs"):
                    qualify_compiler(exe,altered,expected,12,b)
