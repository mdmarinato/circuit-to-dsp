"""Actual joint ideal Eurobuffer routing versus explicit SPICE contact oracle."""
from itertools import product
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase
import numpy as np

from circuit2dsp.bmc037 import ideal_fanout_source
from circuit2dsp.circuit_catalog import load_record
from circuit2dsp.source_completeness import record_completeness
from tests.test_bmc037_normalisation import reference_deck, PROBES, LOADS
from scripts.spice_decks import ac_responses

ROOT = Path(__file__).resolve().parents[1]
COMPILER=ROOT/"node_modules/.bin/vultc"
ALL_LOADS = LOADS * 4
MASKS = tuple((True,*tail) for tail in product((False,True),repeat=3))
INPUTS = np.array([[0,0,0,0],[.7,0,0,0],[0,-.5,0,0],[0,0,.3,0],[0,0,0,.2],
                   [ .25,-.125,.0625,-.5],[-.7,.4,-.3,.9],[0,0,0,0]],dtype=float)


def references():
    decks={}
    for mask in MASKS:
        label="".join("1" if p else "0" for p in mask)
        for i,plugged in enumerate(mask):
            if plugged:
                decks[f"{label}-{i}"]=reference_deck(mask,i)
    assert len(decks)==20
    return ac_responses(decks,[20,1000,20000],probes=PROBES)


def expected_outputs(oracle,mask):
    label="".join("1" if bit else "0" for bit in mask)
    result=np.zeros((len(INPUTS),12))
    for i,plugged in enumerate(mask):
        if plugged:
            row=np.asarray(oracle[f"{label}-{i}"])[1].real
            result+=INPUTS[:,i,None]*row[None,:]
    return result


def js_joint(source):
    with TemporaryDirectory() as tmp:
        path=Path(tmp)/"Circuit.vult";path.write_text(source)
        js=subprocess.check_output([COMPILER,"-jscode",path],timeout=30)
    raw=subprocess.check_output(["node","-e",'''
const {src,input}=JSON.parse(require('fs').readFileSync(0,'utf8')), e={};
new Function(src).call(e);
function run(){
  const c=e.Circuit_fanout_init();
  return input.map(row=>{
    e.Circuit_fanout(c,...row);
    return Array.from({length:12},(_,i)=>e['Circuit_fanout_ret_'+i](c));
  });
}
const a=run(), b=run();if(JSON.stringify(a)!==JSON.stringify(b))throw Error('Reset mismatch');
console.log(JSON.stringify(a));
'''],input=json.dumps({"src":js.decode(),"input":INPUTS.tolist()}).encode(),timeout=20)
    return np.asarray(json.loads(raw),dtype=float)


def native_joint(source):
    with TemporaryDirectory() as tmp:
        work=Path(tmp)
        (work/"Circuit.vult").write_text(source)
        subprocess.run([COMPILER,"-ccode","-o","circuit","Circuit.vult"],cwd=work,check=True,capture_output=True,timeout=30)
        outputs=" << ".join(f'Circuit_fanout_ret_{i}(c)' + (' << " "' if i<11 else '') for i in range(12))
        host='''#include <iostream>
#include <iomanip>
#include "circuit.h"
int main(){
 Circuit_fanout_type c; Circuit_fanout_init(c);
 float a,b,d,e;
 while(std::cin>>a>>b>>d>>e){
 Circuit_fanout(c,a,b,d,e);
 std::cout<<std::setprecision(9)<<'''+outputs+r'''<<"\n";
 }
}
'''
        (work/"host.cpp").write_text(host)
        subprocess.run([shutil.which("c++"),"-O2","-std=c++17","-ffp-contract=off","-I",str(ROOT/"plugins"),
                        "circuit.cpp","host.cpp","-o","host"],cwd=work,check=True,capture_output=True,timeout=30)
        inp=("\n".join(" ".join(map(str,row)) for row in INPUTS)+"\n").encode()
        output=subprocess.check_output([work/"host"],input=inp,timeout=15)
        if output != subprocess.check_output([work/"host"],input=inp,timeout=15):
            raise ValueError("Independent native reset changed output.")
        return np.asarray([[float(x) for x in row.split()] for row in output.decode().splitlines()])


class JointFanoutTest(TestCase):
    def test_population_is_observed_with_explicit_unresolved_source(self):
        record=load_record("bmc037-follower")
        audit=json.loads((ROOT/"database/circuits/bmc037-follower/source-audit.json").read_text())
        self.assertEqual(audit["source"]["sha256"],record["source_revision"]["sha256"])
        self.assertEqual(sum(row["count"] for row in audit["population"]),36)
        self.assertEqual(set(audit["visible_amplifier_pins"]),{str(i) for i in range(1,15)})
        self.assertEqual(set(audit["visible_X1_pins"]),{str(i) for i in range(1,11)})
        self.assertTrue(audit["unresolved"])
        self.assertEqual(record_completeness(record,ROOT),"partial")

    def test_all_undefined_jack_states_refuse_and_loads_explicit(self):
        for mask in product((False,True),repeat=4):
            if not mask[0]:
                with self.assertRaisesRegex(ValueError,"floating"):
                    ideal_fanout_source(mask,ALL_LOADS)
        for mask, loads in (((True,False,True,False),(1000,)),
                            ((True,False,True,1),ALL_LOADS),
                            ((True,False,True,False),ALL_LOADS[:-1]+(999,))):
            with self.assertRaises(ValueError):
                ideal_fanout_source(mask,loads)

    def test_all_rooted_masks_actual_js_twelve_outputs(self):
        oracle=references()
        for mask in MASKS:
            with self.subTest(mask=mask):
                expected=expected_outputs(oracle,mask)
                result=js_joint(ideal_fanout_source(mask,ALL_LOADS))
                self.assertEqual(result.shape,expected.shape)
                self.assertTrue(np.isfinite(result).all())
                self.assertLess(np.max(np.abs(result-expected)),1e-7)
        source=ideal_fanout_source((True,True,True,True),ALL_LOADS)
        # Misroute channel 2's three branches to channel 1.
        mutated=source.replace(" * x2"," * x1")
        self.assertNotEqual(mutated,source)
        self.assertGreater(np.max(np.abs(js_joint(mutated)-expected_outputs(oracle,(True,True,True,True)))),.1)

    def test_all_rooted_masks_native_twelve_outputs(self):
        if not shutil.which("c++"):
            self.skipTest("Native C++ compiler unavailable.")
        oracle=references()
        for mask in MASKS:
            with self.subTest(mask=mask):
                expected=expected_outputs(oracle,mask)
                result=native_joint(ideal_fanout_source(mask,ALL_LOADS))
                self.assertEqual(result.shape,expected.shape)
                self.assertTrue(np.isfinite(result).all())
                self.assertLess(np.max(np.abs(result-expected)),1e-7)
