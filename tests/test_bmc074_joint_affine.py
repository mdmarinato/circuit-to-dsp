"""Two simultaneous independent affine channels against the pinned source oracle."""
from itertools import product
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase

import numpy as np
from circuit2dsp.bmc074 import ideal_dual_affine_source
from circuit2dsp.circuit_catalog import load_record
from circuit2dsp.source_completeness import record_completeness
from scripts.spice_decks import diode_probes
from tests.test_bmc074_affine_controls import POSITIONS, STIMULUS, reference

ROOT=Path(__file__).resolve().parents[1]
COMPILER=ROOT/"node_modules/.bin/vultc"
SOURCE=ideal_dual_affine_source((100000,)*4)
LIMIT=1e-7
CASES=tuple(product(POSITIONS,repeat=2))


def joint_vectors():
    oracle={}
    for p,q in CASES:
        _,_,audio=diode_probes(reference(p,q), STIMULUS,48000,("oneg","opos"))
        oracle[p,q]=np.column_stack((audio["oneg"],audio["opos"]))
    # Independent ideal channels (the supplies are prescribed, not modeled).
    # Every pair of pot settings and every stimulus sample are actually driven
    # simultaneously into one joint compiled callback.
    rows=[]; expected=[]
    for (p1,q1),(p2,q2) in product(CASES,repeat=2):
        for i,x in enumerate(STIMULUS):
            j=len(STIMULUS)-1-i
            rows.append([x,STIMULUS[j],p1,q1,p2,q2])
            expected.append([*oracle[p1,q1][i],*oracle[p2,q2][j]])
    return np.asarray(rows),np.asarray(expected)


def js_joint(source, rows):
    with TemporaryDirectory() as tmp:
        path=Path(tmp)/"Circuit.vult";path.write_text(source)
        js=subprocess.check_output([COMPILER,"-jscode",path],timeout=30)
    raw=subprocess.check_output(["node","-e",'''
const {src,input}=JSON.parse(require('fs').readFileSync(0,'utf8')),e={};
new Function(src).call(e);
for(const p of [-.01,1.01,NaN,Infinity]){
 for(let j=0;j<4;j++){
  const c=[.5,.5,.5,.5];c[j]=p;
  if(e.Circuit_controls_valid(...c))throw Error('invalid control allowed');
 }
}
function run(){
 const c=e.Circuit_quad_init();
 return input.map(row=>{
  if(!e.Circuit_controls_valid(...row.slice(2)))throw Error('invalid control');
  e.Circuit_quad(c,...row);
  return [0,1,2,3].map(i=>e['Circuit_quad_ret_'+i](c));
 });
}
const a=run(),b=run();if(JSON.stringify(a)!==JSON.stringify(b))throw Error('Reset mismatch');
console.log(JSON.stringify(a));
'''],input=json.dumps({"src":js.decode(),"input":rows.tolist()}).encode(),timeout=30)
    return np.asarray(json.loads(raw),dtype=float)


def native_joint(source, rows):
    with TemporaryDirectory() as tmp:
        work=Path(tmp);(work/"Circuit.vult").write_text(source)
        subprocess.run([COMPILER,"-ccode","-o","circuit","Circuit.vult"],cwd=work,
                       check=True,capture_output=True,timeout=30)
        (work/"host.cpp").write_text(r'''#include <iostream>
#include <iomanip>
#include <limits>
#include "circuit.h"
int main(){
 for(float x : {-0.01f,1.01f,std::numeric_limits<float>::quiet_NaN(),std::numeric_limits<float>::infinity()}){
  for(int j=0;j<4;j++){float p[4]={.5f,.5f,.5f,.5f};p[j]=x;
   if(Circuit_controls_valid(p[0],p[1],p[2],p[3]))return 2;}
 }
 Circuit_quad_type c; Circuit_quad_init(c);
 float x1,x2,p1,q1,p2,q2;
 while(std::cin>>x1>>x2>>p1>>q1>>p2>>q2){
  if(!Circuit_controls_valid(p1,q1,p2,q2))return 3;
  Circuit_quad(c,x1,x2,p1,q1,p2,q2);
  std::cout<<std::setprecision(9)<<Circuit_quad_ret_0(c)<<" "<<Circuit_quad_ret_1(c)<<" "
   <<Circuit_quad_ret_2(c)<<" "<<Circuit_quad_ret_3(c)<<"\n";
 }
}
''')
        subprocess.run([shutil.which("c++"),"-O2","-std=c++17","-ffp-contract=off","-I",str(ROOT/"plugins"),
                        "circuit.cpp","host.cpp","-o","host"],cwd=work,check=True,capture_output=True,timeout=30)
        inp=("\n".join(" ".join(map(str,row)) for row in rows)+"\n").encode()
        a=subprocess.check_output([work/"host"],input=inp,timeout=30)
        if a!=subprocess.check_output([work/"host"],input=inp,timeout=30):
            raise ValueError("Independent native reset changed output.")
        # Nine significant digits round-trip the printed binary32 to its
        # actual representable value before measuring against binary64 SPICE.
        return np.asarray([[float(x) for x in row.split()] for row in a.decode().splitlines()],
                          dtype=np.float32).astype(np.float64)


class JointAffineTest(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows,cls.expected=joint_vectors()

    def test_ideal_joint_js_and_independent_channels(self):
        self.assertEqual(self.rows.shape,(5000,6))
        actual=js_joint(SOURCE,self.rows)
        self.assertEqual(actual.shape,self.expected.shape)
        self.assertTrue(np.isfinite(actual).all())
        error=float(np.max(np.abs(actual-self.expected)))
        print(json.dumps({"js_gate":"passed", "observations":actual.size, "max_error_v":error, "strict_abs_limit_v":LIMIT}))
        self.assertLess(error,LIMIT)
        wrong=SOURCE.replace("affine(x2,p2,q2)","affine(x1,p1,q1)")
        self.assertGreater(np.max(np.abs(js_joint(wrong,self.rows)-self.expected)),.1)

    def test_native_reports_strict_representation_failure_without_relaxation(self):
        if not shutil.which("c++"):self.skipTest("C++ compiler unavailable.")
        actual=native_joint(SOURCE,self.rows)
        self.assertEqual(actual.shape,self.expected.shape)
        self.assertTrue(np.isfinite(actual).all())
        errors=np.abs(actual-self.expected)
        nearest=np.abs(self.expected.astype(np.float32).astype(np.float64)-self.expected)
        # Binary32 cannot represent every independently measured target within
        # the strict bound. Record the actual measured failure instead of
        # increasing the existing tolerance or passing the model.
        failures=int(np.count_nonzero(errors>LIMIT))
        floor=int(np.count_nonzero(nearest>LIMIT))
        print(json.dumps({"native_binary32_gate":"refused" if failures else "passed",
                          "strict_abs_limit_v":LIMIT,"observations":errors.size,
                          "max_error_v":float(errors.max()),"failures":failures,
                          "nearest_binary32_floor_failures":floor}))
        self.assertGreater(floor,0)
        self.assertGreaterEqual(failures,floor)
        self.assertGreater(failures,0)

    def test_source_audit_and_loads(self):
        record=load_record("bmc074-positive")
        audit=json.loads((ROOT/"database/circuits/bmc074-positive/source-audit.json").read_text())
        self.assertEqual(audit["source"]["sha256"],record["source_revision"]["sha256"])
        self.assertEqual(sum(row["count"] for row in audit["population"]),36)
        self.assertEqual(set(audit["visible_amplifier_pins"]),set(map(str,range(1,15))))
        self.assertTrue(audit["unresolved"])
        self.assertEqual(record_completeness(record,ROOT),"partial")
        for loads in ([],[100000]*3,[False]*4,[999]*4):
            with self.assertRaises(ValueError):ideal_dual_affine_source(loads)
