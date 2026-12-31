"""Full four-channel ideal signal diagnostic; physical source gaps stay unresolved."""
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase
import numpy as np

from circuit2dsp.circuit_catalog import load_record
from circuit2dsp.bmc067 import ideal_quad_source
from circuit2dsp.source_completeness import record_completeness
from scripts.spice_decks import ac_responses

ROOT = Path(__file__).resolve().parents[1]
COMPILER = ROOT / "node_modules/.bin/vultc"
LOADS = (10_000, 47_000, 100_000, 1_000_000)
PROBES = ("out1", "out2", "out3", "out4")
STIMULI = np.array([[0.,0.,0.,0.], [.5,0.,0.,0.], [0.,-.4,0.,0.],
                    [0.,0.,.3,0.], [0.,0.,0.,-.2], [.1,-.2,.3,-.4],
                    [-.65,.25,-.125,.8], [0.,0.,0.,0.]])


def source_basis(driver):
    """Four explicit source signal paths and four declared output loads."""
    rows = [".netlist"]
    for i, load in enumerate(LOADS, 1):
        # Driver basis: all input jacks plugged, non-driven sources zero.
        rows.extend((f"Vj{i} jack{i} {'in' if i == driver else '0'} 0",
                     f"Rin{i} jack{i} sum{i} 100000",
                     f"Rf{i} amp{i} sum{i} 100000",
                     f"O{i} amp{i} sum{i} 0",
                     f"Riso{i} amp{i} out{i} 1000",
                     f"Rload{i} out{i} 0 {load}"))
    return "\n".join(rows + [".end"])


def joint_source(wrong_route=False):
    source = ideal_quad_source(LOADS)
    if wrong_route:
        # Test-only mutation of the actual generated source, never a product path.
        needle = ") * x2"
        if source.count(needle) != 1:
            raise ValueError("Mutation boundary changed.")
        source = source.replace(needle, ") * x1")
    return source


def js_joint(src, values):
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "Circuit.vult"
        path.write_text(src)
        js = subprocess.check_output([COMPILER,"-jscode",path],timeout=30)
    raw = subprocess.check_output(["node","-e",'''
const {src,input}=JSON.parse(require('fs').readFileSync(0,'utf8')), e={};
new Function(src).call(e);
function run() {
  const c=e.Circuit_quad_init();
  return input.map(row=>{
    e.Circuit_quad(c,...row);
    return [0,1,2,3].map(i=>e['Circuit_quad_ret_'+i](c));
  });
}
const a=run(), b=run();
if(JSON.stringify(a)!==JSON.stringify(b)) throw Error('Reset disagreement');
console.log(JSON.stringify(a));
'''],input=json.dumps({"src":js.decode(),"input":values.tolist()}).encode(),timeout=20)
    return np.asarray(json.loads(raw),dtype=float)


def native_joint(src, values):
    compiler = shutil.which("c++")
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        (work/"Circuit.vult").write_text(src)
        subprocess.run([COMPILER,"-ccode","-o","circuit","Circuit.vult"],cwd=work,
                       capture_output=True,check=True,timeout=30)
        (work/"host.cpp").write_text(r'''
#include <iostream>
#include <iomanip>
#include "circuit.h"
int main() {
    Circuit_quad_type c;
    Circuit_quad_init(c);
    float a,b,d,e;
    while (std::cin >> a >> b >> d >> e) {
        Circuit_quad(c,a,b,d,e);
        std::cout<<std::setprecision(9)<<Circuit_quad_ret_0(c)<<" "
          <<Circuit_quad_ret_1(c)<<" "<<Circuit_quad_ret_2(c)<<" "<<Circuit_quad_ret_3(c)<<"\n";
    }
}
''')
        subprocess.run([compiler,"-O2","-std=c++17","-ffp-contract=off","-I",str(ROOT/"plugins"),
                        "circuit.cpp","host.cpp","-o","host"],cwd=work,capture_output=True,
                       check=True,timeout=30)
        text = "\n".join(" ".join(map(str,row)) for row in values)+"\n"
        actual = subprocess.check_output([work/"host"],input=text.encode(),timeout=15)
        repeat = subprocess.check_output([work/"host"],input=text.encode(),timeout=15)
        if actual != repeat:
            raise ValueError("Independent native initialization disagrees.")
        return np.asarray([[float(x) for x in row.split()] for row in actual.decode().splitlines()])


def independent_matrix():
    variants = {str(i):source_basis(i) for i in range(1,5)}
    responses = ac_responses(variants,[20,1000,20000],probes=PROBES)
    data = np.asarray([responses[str(i)] for i in range(1,5)])
    return data


class QuadInverterSourceAudit(TestCase):
    def test_population_and_unresolved_source_evidence(self):
        record = load_record("bmc067-inverter")
        audit = json.loads((ROOT/"database/circuits/bmc067-inverter/source-audit.json").read_text())
        self.assertEqual(audit["source"]["sha256"],record["source_revision"]["sha256"])
        self.assertEqual(sum(row["count"] for row in audit["population"]),28)
        self.assertEqual(set(audit["visible_amplifier_pins"]),{str(i) for i in range(1,15)})
        self.assertEqual(set(audit["visible_X1_pins"]),{str(i) for i in range(1,11)})
        self.assertEqual([(row["drawing_value"],row["bom_value"]) for row in audit["population"]
                          if row["status"]=="conflict"],[("0.01u","0.1u")])
        self.assertTrue(audit["unresolved"])
        self.assertEqual(record_completeness(record,ROOT),"partial")

    def test_declared_loads_refuse_unknown_or_out_of_scope(self):
        for loads in (None,(1000,), (1000,1000,1000,True), (1000,1000,1000,999),
                      (1000,1000,1000,100_000_001), (1000,1000,1000,33.3)):
            with self.subTest(loads=loads),self.assertRaises(ValueError):
                ideal_quad_source(loads)

    def test_all_four_ideal_signal_paths_one_joint_callback(self):
        data = independent_matrix()
        self.assertEqual(data.shape,(4,3,4))
        gains = np.asarray([-n/(n+1000) for n in LOADS])
        expected = np.diag(gains)
        for i in range(3):
            self.assertLess(np.max(np.abs(data[:,i,:]-expected)),1e-7)
        reference = STIMULI @ data[:,1,:].real
        actual = js_joint(joint_source(),STIMULI)
        self.assertEqual(actual.shape,reference.shape)
        self.assertTrue(np.isfinite(actual).all())
        self.assertLess(np.max(np.abs(actual-reference)),1e-7)
        wrong = js_joint(joint_source(wrong_route=True),STIMULI)
        self.assertGreater(np.max(np.abs(wrong-reference)),.1)

    def test_native_quad_ideal_binary32(self):
        if not shutil.which("c++"):
            self.skipTest("C++ compiler unavailable, native callback not run.")
        data = independent_matrix()
        reference = STIMULI @ data[:,1,:].real
        actual = native_joint(joint_source(),STIMULI)
        self.assertEqual(actual.shape,reference.shape)
        self.assertTrue(np.isfinite(actual).all())
        self.assertLess(np.max(np.abs(actual-reference)),1e-7)

    def test_both_documented_rail_alternatives_without_choosing(self):
        # Supply-only RC alternatives with no physical amplifier current load.
        # This is NOT a TL074 supply rejection or exact physical power model.
        decks = {str(c):f".netlist\nRfeed in out 10\nCbulk out 0 10u\nCbypass out 0 {c}u\n.end"
                 for c in (.01,.1)}
        freq = np.array([100,1000,10000,20000.])
        actual = ac_responses(decks,freq)
        for c in (.01,.1):
            expected = 1/(1+2j*np.pi*freq*10*(10+c)*1e-6)
            self.assertLess(np.max(np.abs(actual[str(c)]-expected)),1e-8)
        self.assertGreater(np.max(np.abs(np.asarray(actual["0.01"])-actual["0.1"])),1e-4)
