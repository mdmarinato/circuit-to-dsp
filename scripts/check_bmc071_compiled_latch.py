"""Standalone C++ settled-state diagnostic, compared to exhaustive Python receipts."""
import json
import subprocess
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
ROOT=Path(__file__).resolve().parents[1]
SOURCE=r'''
#include <iostream>
#include <cstdint>
int settle(int prior,int s,int r){
 int allowed=0;
 for(int p=0;p<4;p++){
  bool q=(p&2)!=0, qb=(p&1)!=0;
  if(q==!(r||qb) && qb==!(s||q))allowed|=(1<<p);
 }
 if(!s&&!r && (prior&~allowed)==0)return prior;
 return allowed;
}
int main(){
 for(int initial: {2,4,6}) {
  for(int value=0;value<4096;value++){
   int state=initial;
   for(int i=5;i>=0;i--){
    int v=(value>>(2*i))&3;
    state=settle(state,(v>>1)&1,v&1);std::cout.put(char(state));
   }
  }
 }
 for(int value=0;value<65536;value++){
  int state[2]={6,6};
  for(int i=3;i>=0;i--){
   int v=(value>>(4*i))&15;
   int a=(v>>2)&3,b=v&3;
   state[0]=settle(state[0],(a>>1)&1,a&1);state[1]=settle(state[1],(b>>1)&1,b&1);
   std::cout.put(char(state[0]));std::cout.put(char(state[1]));
  }
 }
}
'''
def measure():
    prior=json.loads((ROOT/"database/source-revision-audits/bmc071-latch-states-1132.json").read_text())
    with TemporaryDirectory()as td:
        p=Path(td);src=p/"latch.cpp";exe=p/"latch";src.write_text(SOURCE)
        subprocess.run(["c++","-std=c++17","-O2",str(src),"-o",str(exe)],check=True,capture_output=True)
        got=subprocess.run([str(exe)],capture_output=True,check=True,timeout=30).stdout
    rows=[];start=0
    for q in prior["single_latch_rows"]+[{"initial_possible_state_mask":"joint_unknown_both","decisions":prior["joint_decisions"],"trace_sha256":prior["joint_trace_sha256"]}]:
        size=q["decisions"];a=got[start:start+size];start+=size
        actual=sha256(a).hexdigest()
        rows.append({"initial":q["initial_possible_state_mask"],"decision_count":size,"compiled_trace_sha256":actual,
                     "expected_trace_sha256":q["trace_sha256"],"matches":len(a)==size and actual==q["trace_sha256"],
                     "unknown_count":a.count(6),"forbidden_count":a.count(1)})
    if start!=len(got)or set(got)-{1,2,4,6}:raise ValueError("Invalid compiled trace")
    return {"scope":"BMC071_standalone_compiled_Cpp_settled_possible_state_diagnostic","rows":rows,"total_decisions":len(got),
            "matching_trace_groups":sum(q["matches"]for q in rows),"actual_powerup_release_order_timing_qualified":False,
            "Vult_plugin_or_whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
