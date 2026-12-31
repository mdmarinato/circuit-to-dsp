"""Joint compiled outputs versus source-derived five-arm SPICE matrix."""
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase

import numpy as np
from circuit2dsp.bmc068 import ideal_mixer_source
from circuit2dsp.circuit_catalog import load_record
from circuit2dsp.source_completeness import record_completeness
from scripts.spice_decks import ac_responses
from tests.test_bmc068_mixer_inputs import MASKS, deck

ROOT = Path(__file__).resolve().parents[1]
COMPILER = ROOT/"node_modules/.bin/vultc"
LOADS = (47_000, 100_000)
INPUTS = np.array([[0,0,0,0,0], [.2,0,0,0,0], [0,-.15,0,0,0],
                   [0,0,.125,0,0], [0,0,0,-.1,0], [0,0,0,0,.075],
                   [.05,-.025,.1,.125,-.15], [-.2,.15,-.1,.075,.025],
                   [0,0,0,0,0]],dtype=float)


def references():
    variants = {"00000-idle":deck(MASKS[0],None)}
    for mask in MASKS[1:]:
        bits = "".join("1" if bit else "0" for bit in mask)
        for driver, plugged in enumerate(mask):
            if plugged:
                variants[f"{bits}-{driver}"] = deck(mask,driver)
    # Only the declared external load changes, no source components changed.
    variants = {k: v.replace("Rload1 neg 0 100000","Rload1 neg 0 47000") for k,v in variants.items()}
    assert len(variants)==81
    return ac_responses(variants,[20,1000,20000], probes=("neg","pos"))


def target(oracle,mask):
    bits="".join("1" if bit else "0" for bit in mask)
    output=np.zeros((len(INPUTS),2))
    for i,plugged in enumerate(mask):
        if plugged:
            output += INPUTS[:,i,None]*np.asarray(oracle[f"{bits}-{i}"])[1].real[None,:]
    return output


def js_joint(source):
    with TemporaryDirectory() as tmp:
        path=Path(tmp)/"Circuit.vult";path.write_text(source)
        js=subprocess.check_output([COMPILER,"-jscode",path],timeout=30)
    raw=subprocess.check_output(["node","-e",'''
const {src,input}=JSON.parse(require('fs').readFileSync(0,'utf8')), e={};
new Function(src).call(e);
function run(){
 const c=e.Circuit_mix_init();
 return input.map(row=>{e.Circuit_mix(c,...row);return [e.Circuit_mix_ret_0(c),e.Circuit_mix_ret_1(c)]});
}
const a=run();if(JSON.stringify(a)!==JSON.stringify(run()))throw Error('Reset mismatch');
console.log(JSON.stringify(a));
'''],input=json.dumps({"src":js.decode(),"input":INPUTS.tolist()}).encode(),timeout=20)
    return np.asarray(json.loads(raw),dtype=float)


def native_joint(source):
    with TemporaryDirectory() as tmp:
        work=Path(tmp)
        (work/"Circuit.vult").write_text(source)
        subprocess.run([COMPILER,"-ccode","-o","circuit","Circuit.vult"],cwd=work,check=True,capture_output=True,timeout=30)
        (work/"host.cpp").write_text(r'''#include <iostream>
#include <iomanip>
#include "circuit.h"
int main(){
 Circuit_mix_type c; Circuit_mix_init(c);
 float a,b,d,e,f;
 while(std::cin>>a>>b>>d>>e>>f){
 Circuit_mix(c,a,b,d,e,f);
 std::cout<<std::setprecision(9)<<Circuit_mix_ret_0(c)<<" "<<Circuit_mix_ret_1(c)<<"\n";
 }
}
''')
        subprocess.run([shutil.which("c++"),"-O2","-std=c++17","-ffp-contract=off","-I",str(ROOT/"plugins"),
                        "circuit.cpp","host.cpp","-o","host"],cwd=work,check=True,capture_output=True,timeout=30)
        inp=("\n".join(" ".join(map(str,row)) for row in INPUTS)+"\n").encode()
        raw=subprocess.check_output([work/"host"],input=inp,timeout=15)
        if raw!=subprocess.check_output([work/"host"],input=inp,timeout=15):
            raise ValueError("Independent native reset changed output.")
        return np.asarray([[float(x) for x in row.split()] for row in raw.decode().splitlines()])


class JointMixerTest(TestCase):
    def test_audit_preserves_unknowns_and_conflict(self):
        record=load_record("bmc068-positive")
        audit=json.loads((ROOT/"database/circuits/bmc068-positive/source-audit.json").read_text())
        self.assertEqual(audit["source"]["sha256"],record["source_revision"]["sha256"])
        self.assertEqual(sum(row["count"] for row in audit["population"]),30)
        self.assertEqual(set(audit["visible_amplifier_pins"]),set(map(str,range(1,9))))
        self.assertEqual(set(audit["visible_X1_pins"]),set(map(str,range(1,11))))
        self.assertTrue(audit["unresolved"])
        self.assertEqual(record_completeness(record,ROOT),"partial")
        self.assertEqual(record_completeness(load_record("bmc068-negative"),ROOT),"partial")

    def test_no_implicit_mask_or_load(self):
        for mask,loads in (((True,)*4,LOADS),((1,)*5,LOADS),((True,)*5,(100000,)),
                           ((True,)*5,(100000,999)),((True,)*5,(True,100000))):
            with self.assertRaises(ValueError):
                ideal_mixer_source(mask,loads)

    def test_all_masks_actual_joint_js(self):
        oracle=references()
        for mask in MASKS:
            result=js_joint(ideal_mixer_source(mask,LOADS))
            expected=target(oracle,mask)
            with self.subTest(mask=mask):
                self.assertEqual(result.shape,expected.shape)
                self.assertTrue(np.isfinite(result).all())
                self.assertLess(np.max(np.abs(result-expected)),1e-7)
        # A dropped branch and reversed sign must be visible.
        full=ideal_mixer_source(MASKS[-1],LOADS)
        wrong=full.replace(" + x5","")
        self.assertGreater(np.max(np.abs(js_joint(wrong)-target(oracle,MASKS[-1]))),.01)
        self.assertGreater(np.max(np.abs(-js_joint(full)-target(oracle,MASKS[-1]))),.01)

    def test_all_masks_actual_joint_native(self):
        if not shutil.which("c++"):
            self.skipTest("Native C++ compiler unavailable.")
        oracle=references()
        for mask in MASKS:
            result=native_joint(ideal_mixer_source(mask,LOADS))
            expected=target(oracle,mask)
            with self.subTest(mask=mask):
                self.assertEqual(result.shape,expected.shape)
                self.assertTrue(np.isfinite(result).all())
                self.assertLess(np.max(np.abs(result-expected)),1e-7)
