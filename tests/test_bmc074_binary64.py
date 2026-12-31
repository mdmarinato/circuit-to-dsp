"""Explicit independent binary64 host; do not reinterpret generated Vult float32."""
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase
import numpy as np

from circuit2dsp.bmc074 import ideal_dual_affine_cpp64, ideal_dual_affine_source
from tests.test_bmc074_joint_affine import joint_vectors, js_joint, LIMIT

LOADS=(100000,)*4


def native64(rows):
    with TemporaryDirectory() as tmp:
        work=Path(tmp)
        (work/"affine.hpp").write_text(ideal_dual_affine_cpp64(LOADS))
        (work/"host.cpp").write_text(r'''
#include <iostream>
#include <iomanip>
#include <limits>
#include "affine.hpp"
using bmc074_ideal64::process;
int main(){
 std::array<double,4> out={123,124,125,126};
 const auto original=out;
 // Invalid input/control or overflow must not change any output.
 const double nan=std::numeric_limits<double>::quiet_NaN(), inf=std::numeric_limits<double>::infinity();
 for(double x : {-0.01,1.01,nan,inf}){
  for(int j=0;j<4;j++){
   double p[4]={.5,.5,.5,.5};p[j]=x;
   if(process(.1,-.1,p[0],p[1],p[2],p[3],out)||out!=original)return 2;
  }
 }
 if(process(nan,.2,.5,.5,.5,.5,out)||out!=original)return 3;
 if(process(.2,inf,.5,.5,.5,.5,out)||out!=original)return 4;
 if(process(std::numeric_limits<double>::max(),.2,1,.5,.5,.5,out)||out!=original)return 5;
 double x1,x2,p1,q1,p2,q2;
 while(std::cin>>x1>>x2>>p1>>q1>>p2>>q2){
  if(!process(x1,x2,p1,q1,p2,q2,out))return 6;
  std::cout<<std::setprecision(17)<<out[0]<<" "<<out[1]<<" "<<out[2]<<" "<<out[3]<<"\n";
 }
}
''')
        subprocess.run([shutil.which("c++"),"-O2","-std=c++17","-ffp-contract=off","host.cpp","-o","host"],
                       cwd=work,check=True,capture_output=True,timeout=30)
        inp=("\n".join(" ".join(map(str,row)) for row in rows)+"\n").encode()
        raw=subprocess.check_output([work/"host"],input=inp,timeout=30)
        if raw!=subprocess.check_output([work/"host"],input=inp,timeout=30):
            raise ValueError("Repeated binary64 host differed.")
        return np.asarray([[float(x) for x in row.split()] for row in raw.decode().splitlines()])


class AffineBinary64Test(TestCase):
    def test_native_double_against_same_twenty_thousand_spice_targets(self):
        if not shutil.which("c++"):self.skipTest("Native C++ compiler unavailable.")
        rows,expected=joint_vectors()
        native=native64(rows)
        javascript=js_joint(ideal_dual_affine_source(LOADS),rows)
        self.assertEqual(native.shape,expected.shape)
        self.assertTrue(np.isfinite(native).all())
        error=float(np.max(np.abs(native-expected)))
        cross=float(np.max(np.abs(native-javascript)))
        print(json.dumps({"handwritten_native_binary64":"passed","observations":native.size,
                          "max_error_v":error,"max_js_difference_v":cross,
                          "strict_abs_limit_v":LIMIT}))
        self.assertLess(error,LIMIT)
        self.assertLess(cross,1e-12)

    def test_no_implicit_load(self):
        for loads in (None,[100000]*3,[False]*4,[999]*4):
            with self.assertRaises(ValueError):ideal_dual_affine_cpp64(loads)
