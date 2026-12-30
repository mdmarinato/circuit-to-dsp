"""Explicit ngspice AC wrdata precision avoids a false KCL refusal."""
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
import unittest

from circuit2vult.automatic import convert
from scripts.check_mna_series_variants import STRATA,deck
from scripts.spice_decks import load_spice,ac_responses

ROOT=Path(__file__).resolve().parents[1]


@unittest.skipUnless((ROOT/"node_modules/.bin/vultc").is_file() and shutil.which("node") and shutil.which("c++"),
                     "Pinned Vult, Node and C++ required")
class ACPrecisionTests(unittest.TestCase):
    def test_ac_does_not_inherit_wrdata_digit_setting(self):
        netlist=deck(STRATA[1],("C","R","L")).decode()
        first=ac_responses({"owned":netlist},[57021.53605388993],probes=["a","out"],current_probes=["l1"])
        spice=load_spice()
        spice.ngSpice_Init(*([None]*7))
        self.assertEqual(spice.ngSpice_Command(b"set numdgt=6"),0)
        second=ac_responses({"owned":netlist},[57021.53605388993],probes=["a","out"],current_probes=["l1"])
        self.assertEqual(first,second)

    def test_damped_low_crl_reference_conservation_no_threshold_relaxation(self):
        with TemporaryDirectory() as tmp:
            p=Path(tmp)/"in.cir";p.write_bytes(deck(STRATA[1],("C","R","L")))
            out=Path(tmp)/"out"
            r=convert(p,out,mna_kernel_rlc=True)
            self.assertEqual(r["status"],"passed",r.get("mna_audit",{}).get("reason"))
            report=r["mna_audit"]["conservation"]
            self.assertEqual(report["reference_limits"],{"kcl_absolute_a_per_v":2e-10,
                                                          "branch_absolute_v_per_v":2e-8,"relative":1e-7})
            self.assertLess(report["targets"]["reference"]["kcl_a_per_v"]["a"]["peak_abs"],1e-12)
            self.assertTrue(out.exists())
