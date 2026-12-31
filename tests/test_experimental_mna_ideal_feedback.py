"""Exact ideal amplifier constraints remain separate from finite gain."""

from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from circuit2dsp.kicad_spice import read_uploaded_netlist
from circuit2vult.automatic import convert
from circuit2vult.validate import compare_filter
from circuit2vult.vultgen.linear import LinearCircuitToVult
from circuit2vult.vultgen.linear_kernel import reduce_independent_storage
from scripts.check_mna_native_render import render_native
from scripts.report_rc_fidelity import render_filter
from scripts.spice_decks import ac_responses

ROOT=Path(__file__).resolve().parents[1]
FIXTURE=ROOT/"examples/sallen_key.cir"
FS=48000
HZ=np.array([20.,100.,500.,1000.,4000.,12000.,20000.])
MAPPED=FS/np.pi*np.tan(np.pi*HZ/FS)
S=2j*np.pi*MAPPED


def model(data,*,swap=False):
    graph=read_uploaded_netlist(data)
    x=LinearCircuitToVult()
    x.add_vsource("VIN","in","0")
    for part in graph["components"]:
        nodes=[pin["node"] for pin in part["pins"]]
        if part["kind"]=="o":
            x.add_ideal_opamp_constraint(part["id"],*nodes)
        else:
            value=part["value"]
            if swap and part["kind"]=="c":
                value=5e-9 if part["id"]=="c1" else 20e-9
            {"r":x.add_resistor,"c":x.add_capacitor}[part["kind"]](part["id"],*nodes,value)
    return x.build_mna()


def response(kernel):
    result=[]
    for f in HZ:
        z=np.exp(-2j*np.pi*f/FS)
        states=np.linalg.solve(np.eye(2)-z*np.asarray(kernel.transition),
                               np.asarray(kernel.drive)*(1+z))
        result.append(np.asarray(kernel.observe)@states+kernel.direct)
    return np.array(result)


class IdealConstraintTests(unittest.TestCase):
    def test_exact_dc_inverter_and_zero_input_current_constraint(self):
        x=LinearCircuitToVult()
        x.add_vsource("VIN","in","0")
        x.add_resistor("R1","in","minus",1000.)
        x.add_resistor("R2","out","minus",2000.)
        x.add_ideal_opamp_constraint("OA","out","minus","0")
        m=x.build_mna()
        sol=np.linalg.solve(m.G,m.B[:,0])
        self.assertAlmostEqual(sol[m.node_map["minus"]-1],0.,places=12)
        self.assertAlmostEqual(sol[m.node_map["out"]-1],-2.,places=12)
        self.assertAlmostEqual(sol[-1],.001,places=12)
        row=m.G[-1,:]
        self.assertEqual(np.count_nonzero(row),1)
        self.assertEqual(row[m.node_map["minus"]-1],-1.)

    def test_ideal_sallen_key_state_and_internal_probes_match_closed_form(self):
        m=model(FIXTURE.read_bytes())
        h=1/(1+S*(10000+10000)*5e-9+S*S*10000*10000*20e-9*5e-9)
        stage=h*(1+S*10000*5e-9)
        expected={"a":stage,"b":h,"out":h,"c1":stage-h,"c2":h}
        native=np.array(ac_responses({"fixture":FIXTURE.read_text()},MAPPED,
                                     probes=("a","b","out"))["fixture"])
        for index,name in enumerate(("a","b","out")):
            y=response(reduce_independent_storage(m,name))
            np.testing.assert_allclose(y,expected[name],atol=1e-12,rtol=1e-10)
            # SPICE uses the existing independent high-gain proxy, not an
            # exact nullor. The finite proxy agrees within the defined limit.
            np.testing.assert_allclose(y,native[:,index],atol=2e-8,rtol=1e-7)
        for name in ("c1","c2"):
            actual=response(reduce_independent_storage(m,name,probe="capacitor"))
            np.testing.assert_allclose(actual,expected[name],atol=1e-12,rtol=1e-10)
        swapped=response(reduce_independent_storage(model(FIXTURE.read_bytes(),swap=True),"out"))
        self.assertGreater(np.max(np.abs(swapped-h)),.1)

    def test_degenerate_or_inconsistent_ideal_constraint_refused(self):
        x=LinearCircuitToVult()
        with self.assertRaises(ValueError):
            x.add_ideal_opamp_constraint("O1","0","a","b")
        with self.assertRaises(ValueError):
            x.add_ideal_opamp_constraint("O1","out","a","a")
        x.add_vsource("VIN","in","0")
        x.add_capacitor("C1","out","0",100e-9)
        x.add_ideal_opamp_constraint("O1","out","0","in")
        with self.assertRaises(ValueError):
            reduce_independent_storage(x.build_mna(),"out")


@unittest.skipUnless((ROOT/"node_modules/.bin/vultc").is_file() and shutil.which("node") and shutil.which("c++"),
                     "Pinned Vult, Node and native C++ required.")
class IdealCompiledTests(unittest.TestCase):
    def test_independent_ideal_source_matches_checked_cli_and_native_target(self):
        data=FIXTURE.read_bytes()
        m=model(data)
        candidate=reduce_independent_storage(m,"out").source()
        u=np.zeros(8192);u[0]=1.
        with TemporaryDirectory() as tmp:
            out=Path(tmp)/"product"
            report=convert(FIXTURE,out)
            self.assertEqual(report["status"],"passed")
            original,_=render_filter((out/"Circuit.vult").read_text(),u)
        js,_=render_filter(candidate,u)
        cpp,_=render_native(candidate,u)
        np.testing.assert_allclose(original,js,atol=1e-10,rtol=0)
        np.testing.assert_allclose(cpp,js,atol=1e-7,rtol=0)
        basis=np.exp(-2j*np.pi*HZ[:,None]*np.arange(len(u))/FS)
        native=np.array(ac_responses({"fixture":data.decode()},MAPPED)["fixture"])
        np.testing.assert_allclose(basis@cpp,native,atol=2e-6,rtol=1e-6)
        self.assertTrue(compare_filter("ideal",data.decode(),candidate).passou)
