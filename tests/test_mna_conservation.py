"""Independent physical graph relations catch consistently flipped probe points."""
from copy import deepcopy
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest

from circuit2vult.automatic import convert
from scripts.mna_conservation import conservation
from scripts.verify_mna_receipt import validate_report

ROOT=Path(__file__).resolve().parents[1]


@unittest.skipUnless((ROOT/"node_modules/.bin/vultc").is_file() and shutil.which("node") and shutil.which("c++"),
                     "Pinned Vult, Node and C++ required")
class ConservationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import json
        temp=TemporaryDirectory();cls.addClassCleanup(temp.cleanup)
        cls.root=Path(temp.name);cls.cases={}
        for profile,name,options in (("rc","bridge_rc",{"mna_audit":True}),
                                     ("rlc","series_rlc_high_pass",{"mna_audit_rlc":True}),
                                     ("rlc-kernel","series_rlc_high_pass",{"mna_kernel_rlc":True})):
            path=ROOT/"examples"/(name+".cir");out=cls.root/profile
            r=convert(path,out,**options)
            if r["status"]!="passed":raise AssertionError(r.get("mna_audit",{}).get("reason"))
            cls.cases[profile]=(path.read_bytes(),(out/"circuit.cir").read_bytes(),
                                (out/"Circuit.vult").read_bytes(),json.loads((out/"report.json").read_text()))

    def test_three_actual_profiles_preserve_all_graph_relations(self):
        for profile,(_,_,_,r) in self.cases.items():
            with self.subTest(profile=profile):
                result=conservation(r["graph"],r["mna_audit"])
                self.assertEqual(result["status"],"passed",result)
                self.assertEqual(set(result["targets"]),{"reference","js","native"} if profile=="rlc-kernel" else {"reference","js"})

    def test_consistently_flipped_direct_current_fails_physical_relations(self):
        data,deck,source,report=self.cases["rlc-kernel"]
        report=deepcopy(report)
        points=report["mna_audit"]["probes"]["inductor:l1"]["frequency_points"]
        for name in ("reference_re_im","js_re_im","native_re_im"):
            points[name]=[[-a,-b] for a,b in points[name]]
        # Each probe's comparison is internally consistent, so this is
        # a falsifier for the new independent graph relation, not the
        # old aggregate or receipt identity gate.
        self.assertEqual(validate_report(data,deck,source,report,profile="rlc-kernel")[0]["integrity"],"verified")
        outcome=conservation(report["graph"],report["mna_audit"])
        self.assertEqual(outcome["status"],"failed")
        self.assertFalse(outcome["targets"]["reference"]["branch_relation_v_per_v"]["inductor:l1"]["passed"])

    def test_consistently_flipped_capacitor_voltage_fails_physical_relations(self):
        data,deck,source,report=self.cases["rc"]
        report=deepcopy(report)
        points=report["mna_audit"]["probes"]["capacitor:c1"]["frequency_points"]
        for name in ("reference_re_im","js_re_im"):
            points[name]=[[-a,-b] for a,b in points[name]]
        self.assertEqual(validate_report(data,deck,source,report,profile="rc")[0]["integrity"],"verified")
        outcome=conservation(report["graph"],report["mna_audit"])
        self.assertEqual(outcome["status"],"failed")
        self.assertFalse(outcome["targets"]["reference"]["branch_relation_v_per_v"]["capacitor:c1"]["passed"])
