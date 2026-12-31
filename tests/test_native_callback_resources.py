"""Fail-closed local callback resource evidence checks."""
import platform
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scripts import check_native_callback_resources as study


class NativeCallbackResourceTests(unittest.TestCase):
    def test_real_allocator_controls_and_missing_guard(self):
        if (platform.system()!="Linux" or platform.machine()!="x86_64" or
            platform.libc_ver()[0]!="glibc" or not shutil.which("gcc")):
            self.skipTest("local Linux glibc x86-64 C toolchain required")
        with TemporaryDirectory() as t:
            lib,exe=study.compile_guard(Path(t))
            result=study.controls(lib,exe)
        self.assertTrue(result["missing_guard_refused"])
        self.assertTrue(all(result["witnesses"]["positive"]["calls"][k]>0 for k in study.APIS))
        self.assertFalse(any(result["witnesses"]["inactive"]["calls"].values()))
        self.assertNotEqual(result["witnesses"]["mode"]["before"],result["witnesses"]["mode"]["after"])

    def test_guard_requires_every_callback_including_clap_reset(self):
        zeros=" ".join(["0"]*10)
        valid=f"cost 4 4 100\nguard process 4 0 0 0 0 0 {zeros}\nguard reset 1 0 0 0 0 0 {zeros}"
        got,cost=study.parse_host(valid,2,1,"reset","clap")
        self.assertEqual(got["process"]["callbacks"],4)
        self.assertEqual(got["reset"]["callbacks"],1)
        self.assertEqual(cost["frames"],4)
        for malformed in (valid.replace("guard reset 1","guard reset 0"),
                          valid.replace("guard process 4","guard process 3"),
                          valid.replace("cost 4 4","cost 4 3"),
                          valid+"\nextra assertion",
                          valid.replace("guard process 4 0 0 0","guard process 4 0 2 0")):
            with self.assertRaises(ValueError):
                study.parse_host(malformed,2,1,"reset","clap")

    def test_actual_violation_not_hidden_in_parser(self):
        values=[1]+[0]*9
        prefix=" ".join(map(str,values))
        zeros=" ".join(["0"]*10)
        text=f"cost 2 2 99\nguard process 2 1 1 2 8064 16256 {prefix}\nguard reset 0 0 0 0 0 0 {zeros}"
        guard,_=study.parse_host(text,2,1,"fresh","vst3")
        self.assertEqual(guard["process"]["first_alloc_callback"],1)
        self.assertEqual(guard["process"]["calls"]["malloc"],1)
        self.assertEqual(guard["process"]["first_mode_callback"],2)
        self.assertEqual(guard["process"]["first_mode_after"],16256)

    def test_frozen_report_and_irregular_count_guard(self):
        with TemporaryDirectory() as t:
            p=Path(t)/"invalid.json";p.write_text("{}")
            with self.assertRaisesRegex(ValueError,"exact checkpoint"):
                study.prior_map(p)
        self.assertEqual(study.expected_calls(1,0),1)
        self.assertEqual(study.expected_calls(8,0),2)
        self.assertEqual(study.expected_calls(9,0),3)
        self.assertEqual(study.expected_calls(513,257),2)
