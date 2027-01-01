"""Compile source gate composition; preserve uncertain input and joint output possibilities."""
import itertools
import json
import subprocess
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
ROOT=Path(__file__).resolve().parents[1]
KINDS=("AND","OR","XOR","NAND","NOR","XNOR")
SOURCE=r'''
#include <iostream>
int op(int mode,int a,int b){
 switch(mode){
 case 0:return a&b;case 1:return a|b;case 2:return a^b;
 case 3:return !(a&b);case 4:return !(a|b);case 5:return !(a^b);
 }
 return -1;
}
int main(){
 for(int mode=0;mode<6;mode++)
  for(int a=1;a<=3;a++)for(int b=1;b<=3;b++)for(int c=1;c<=3;c++)for(int d=1;d<=3;d++){
   unsigned mask=0;
   for(int i=0;i<16;i++){
    int w=(i>>3)&1,x=(i>>2)&1,y=(i>>1)&1,z=i&1;
    if(!(a&(1<<w))||!(b&(1<<x))||!(c&(1<<y))||!(d&(1<<z)))continue;
    int q12=op(mode,w,x),q34=op(mode,y,z),all=op(mode,q12,q34);
    mask|=1u<<(q12*4+q34*2+all);
   }
   std::cout.put(char(mask));
  }
}
'''
def oracle(rows,masks):
    out=0
    for q in rows:
        if all(m&(1<<bit)for m,bit in zip(masks,q["input_bits"])):
            a,b,c=q["original_output_bits"];out|=1<<(4*a+2*b+c)
    return out
def measure():
    prior=json.loads((ROOT/"database/source-revision-audits/bmc072-truth-tables-1142.json").read_text())
    expected=[]
    for kind in KINDS:
        rows=[q for q in prior["rows"]if q["population"]==kind]
        expected.extend(oracle(rows,m)for m in itertools.product((1,2,3),repeat=4))
    with TemporaryDirectory()as td:
        p=Path(td);src=p/"logic.cpp";exe=p/"logic";src.write_text(SOURCE)
        subprocess.run(["c++","-std=c++17","-O2",str(src),"-o",str(exe)],check=True,capture_output=True)
        a=subprocess.run([str(exe)],check=True,capture_output=True,timeout=30).stdout
    if len(a)!=len(expected)or any(x==0 for x in a):raise ValueError("Incomplete compiled trace")
    rows=[]
    for i,kind in enumerate(KINDS):
        got=a[i*81:(i+1)*81];w=bytes(expected[i*81:(i+1)*81])
        rows.append({"population":kind,"joint_output_masks":list(got),"reference_sha256":sha256(w).hexdigest(),
                     "compiled_sha256":sha256(got).hexdigest(),"matches":sum(p==q for p,q in zip(w,got)),
                     "ambiguous_joint_outputs":sum(v.bit_count()>1 for v in got)})
    return {"scope":"BMC072_compiled_boolean_source_table_and_uncertain_input_joint_masks",
            "input_mask_meanings":{"1":"known_low","2":"known_high","3":"unknown"},"rows":rows,"total_cases":len(a),
            "matching_cases":sum(q["matches"]for q in rows),"uncertain_output_tuple_cases":sum(q["ambiguous_joint_outputs"]for q in rows),
            "actual_analog_and_propagation_qualified":False,"Vult_plugin_or_whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
