"""Oriented algebraic voltage-source current probes, offline only."""
from dataclasses import replace
from pathlib import Path
import shutil
import unittest

import numpy as np

from circuit2vult.vultgen.linear_kernel import reduce_independent_storage
from scripts import check_mna_reduction as audit
from scripts.check_mna_native_render import render_native
from scripts.report_rc_fidelity import render_filter
from scripts.spice_decks import ac_responses
from tests.test_experimental_mna_feedback_export import bench,REFERENCE,INVERTING_REFERENCE
from tests.test_experimental_mna_ideal_feedback import model,FIXTURE

ROOT=Path(__file__).resolve().parents[1]
HZ=audit.HZ
MAPPED=audit.FS/np.pi*np.tan(np.pi*HZ/audit.FS)
S=2j*np.pi*MAPPED


def reduced_response(kernel):
    rows=[]
    for f in HZ:
        z=np.exp(-2j*np.pi*f/audit.FS)
        x=np.linalg.solve(np.eye(2)-z*np.asarray(kernel.transition),np.asarray(kernel.drive)*(1+z))
        rows.append(np.asarray(kernel.observe)@x+kernel.direct)
    return np.asarray(rows)


class SourceCurrentTests(unittest.TestCase):
    def test_oriented_branch_rows_match_direct_mna_and_independent_ngspice(self):
        for inv,reference in ((False,REFERENCE),(True,INVERTING_REFERENCE)):
            m=bench(inverting=inv)
            names=("VIN","Eraw","Ebuf")
            self.assertEqual([b.name for b in m.voltage_branches],list(names))
            direct=np.asarray([np.linalg.solve(m.G+s*m.C,m.B[:,0]) for s in S])
            measured=np.asarray(ac_responses({"owned":reference},MAPPED,probes=("out",),
                                             voltage_current_probes=names)["owned"])[:,1:]
            for i,b in enumerate(m.voltage_branches):
                with self.subTest(inverting=inv,branch=b.name):
                    actual=reduced_response(reduce_independent_storage(m,b.name,probe="voltage_branch"))
                    np.testing.assert_allclose(actual,direct[:,b.row],atol=1e-12,rtol=1e-10)
                    np.testing.assert_allclose(actual,measured[:,i],atol=audit.CURRENT_ATOL,rtol=audit.RTOL)

    def test_ideal_output_current_matches_exact_analytic_orientation_and_proxy(self):
        m=model(FIXTURE.read_bytes())
        h=1/(1+S*20000*5e-9+S*S*10000*10000*20e-9*5e-9)
        stage=h*(1+S*10000*5e-9)
        expected=S*20e-9*(stage-h)
        source=reduce_independent_storage(m,"o1",probe="voltage_branch")
        actual=reduced_response(source)
        np.testing.assert_allclose(actual,expected,atol=1e-12,rtol=1e-10)
        proxy=np.asarray(ac_responses({"owned":FIXTURE.read_text()},MAPPED,probes=("out",),
                                      voltage_current_probes=("eo1",))["owned"])[:,1]
        np.testing.assert_allclose(actual,proxy,atol=audit.CURRENT_ATOL,rtol=audit.RTOL)
        self.assertGreater(np.max(abs(-actual-expected)),1e-7)

    def test_altered_branch_orientation_and_row_are_refused(self):
        m=bench()
        b=m.voltage_branches[-1]
        for corrupt in (replace(b,positive=b.negative,negative=b.positive),replace(b,row=b.row-1),
                        replace(b,kind="V")):
            with self.subTest(corrupt=corrupt):
                with self.assertRaises(ValueError):
                    reduce_independent_storage(replace(m,voltage_branches=[*m.voltage_branches[:-1],corrupt]),
                                               b.name,probe="voltage_branch")
        with self.assertRaises(ValueError):
            reduce_independent_storage(m,"missing",probe="voltage_branch")

    def test_explicit_ngspice_current_vector_scope(self):
        for names in (("l1",),("v(raw)",),("e1;quit",),("VIN","vin")):
            with self.subTest(names=names),self.assertRaises(ValueError):
                ac_responses({"owned":REFERENCE},MAPPED,voltage_current_probes=names)


@unittest.skipUnless((ROOT/"node_modules/.bin/vultc").is_file() and shutil.which("node") and shutil.which("c++"),
                     "Pinned Vult, Node and C++ required")
class CompiledSourceCurrentTests(unittest.TestCase):
    def test_finite_buffer_output_branch_compiled_js_and_native(self):
        s=reduce_independent_storage(bench(),"Ebuf",probe="voltage_branch").source()
        u=np.zeros(audit.SAMPLES);u[0]=1.
        js,_=render_filter(s,u);cpp,_=render_native(s,u)
        basis=np.exp(-2j*np.pi*HZ[:,None]*np.arange(len(u))/audit.FS)
        reference=np.asarray(ac_responses({"owned":REFERENCE},MAPPED,probes=("out",),
                                         voltage_current_probes=("Ebuf",))["owned"])[:,1]
        np.testing.assert_allclose(basis@js,reference,atol=audit.CURRENT_ATOL,rtol=audit.RTOL)
        np.testing.assert_allclose(basis@cpp,reference,atol=audit.NATIVE_CURRENT_ATOL,rtol=audit.NATIVE_RTOL)
        self.assertLessEqual(np.max(abs(cpp-js)),audit.NATIVE_WAVEFORM_A)
