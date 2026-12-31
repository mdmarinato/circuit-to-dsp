"""Independent integer ADSR reference versus exact extracted original host core.

Fixed table bytes, output-before-update order, logical gate/control events.
Explicit 16/32-bit quantities; no AVR interrupt scheduling, ADC acquisition,
port registers, DAC voltage, music or physical measurement. No clamp is added
if original nominal DAC-code range is violated.
"""
import argparse,bisect
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_envelope2_intake import pinned
from scripts.check_len_envelope2_tables import inventory,TABLES
from scripts.check_len_envelope2_host_core import compile_run,SCENARIOS,MAX_TICKS

PRIOR_SHA="6cce66ef4e4f604395998f26b3d72fa5e79d406344e15a43708647051f5fe241"
FRESH={
 "edge_fast_zero_sustain":"C 0 0 0 0 0 0\nC 1 0 0 0 0 1\nG 0 1\nG 1 1\nT 16\nG 0 0\nG 1 0\nT 20\n",
 "edge_fast_max_sustain":"C 0 0 0 1023 0 1\nC 1 0 0 1023 0 0\nG 0 1\nG 1 1\nT 16\nG 0 0\nG 1 0\nT 32\n",
 "slow_edge_retrigger":"C 0 1023 1023 1023 1023 1\nC 1 1023 1023 0 1023 0\nG 0 1\nG 1 1\nT 1000\nG 0 0\nT 450\nG 0 1\nG 1 0\nT 2048\n",
 "mid_attack_curve_switch":"C 0 200 200 650 111 0\nG 0 1\nT 130\nC 0 200 200 650 111 1\nT 1024\nG 0 0\nT 5000\n",
 "sustain_update_and_opposite_gate":"C 0 10 20 400 50 1\nC 1 15 25 900 60 0\nG 0 1\nT 800\nG 1 1\nT 800\nC 0 10 20 900 50 1\nC 1 15 25 20 60 0\nT 1000\nG 0 0\nT 150\nG 1 0\nG 0 1\nT 900\nG 0 0\nT 7000\n",
}


class ReferenceEnvelope:
    def __init__(self,tables,*,wrong_log_divisor=False):
        self.tables=tables;self.a=self.d=self.r=512;self.s=1000
        self.log=False;self.phase="off";self.pos=self.out=self.offset=0
        self.wrong_log_divisor=wrong_log_divisor

    def controls(self,a,d,s,r,log):
        table=self.tables["TimeInputMap"];divisor=2 if self.wrong_log_divisor else 4
        self.log=bool(log)
        self.a=table[a];self.d=table[d]//(divisor if log else 1);self.r=table[r]//(divisor if log else 1)
        self.s=4095 if s>=1023 else 4*s

    def inverse(self,name,value):
        table=self.tables[name]
        # Original upper index is 1023 even though there is one extra
        # interpolation endpoint. Equal-or-above endpoint uses 1023.
        return 0 if value==0 else 1023 if value>=table[1023] else bisect.bisect_left(table,value,0,1024)

    def interp(self,name,value):
        table=self.tables[name];idx,rem=divmod(value,4);lo,hi=table[idx],table[idx+1]
        # Two separately rounded half additions, not a single unrounded lerp.
        initial=(lo+(hi if rem&1 else lo))//2
        return (initial+(hi if rem&2 else lo))//2

    def set_phase(self,phase):
        self.phase=phase
        if phase=="attack":
            self.pos=((4*self.inverse("LogAttackMap",self.out) if self.log else self.out)<<12)&0xffffffff
            self.offset=0
        elif phase=="decay":
            self.out=4095
            self.pos=((4*self.inverse("LogDecayMap",self.s) if self.log else self.s)<<12)&0xffffffff
            self.offset=self.s
        elif phase=="sustain":self.pos=0;self.out=self.s
        elif phase=="release":
            value=(4095-self.out)&0xffff
            self.pos=((4*self.inverse("LogDecayMap",value) if self.log else value)<<12)&0xffffffff
            self.offset=0
        elif phase=="off":self.pos=self.out=0

    def gate(self,high):
        if high:self.set_phase("attack")
        elif self.phase not in ("off","release"):self.set_phase("release")

    def tick(self):
        if self.phase=="off":return
        if self.phase=="sustain":self.out=self.s;return
        amount={"attack":self.a,"decay":self.d,"release":self.r}[self.phase]
        self.pos=(self.pos+amount)&0xffffffff
        if self.pos>>24:
            self.set_phase({"attack":"decay","decay":"sustain","release":"off"}[self.phase])
            return
        v=(self.pos>>12)&0xffff
        if self.log:v=self.interp("LogAttackMap" if self.phase=="attack" else "LogDecayMap",v)
        self.out=(v if self.phase=="attack" else 4095-v+(self.offset if self.phase=="decay" else 0))&0xffff


def reference(events,tables,*,wrong_log_divisor=False):
    states=[ReferenceEnvelope(tables,wrong_log_divisor=wrong_log_divisor) for _ in range(2)]
    data=[]
    for line in events.splitlines():
        op,*args=line.split();values=list(map(int,args))
        if op=="C":
            ch,a,d,s,r,l=values
            if ch not in (0,1) or l not in (0,1) or min(a,d,s,r)<0 or max(a,d,s,r)>1023:raise ValueError("Invalid control event.")
            states[ch].controls(a,d,s,r,l)
        elif op=="G":
            ch,high=values
            if ch not in (0,1) or high not in (0,1):raise ValueError("Invalid gate event.")
            states[ch].gate(high)
        elif op=="T":
            n,=values
            if n<1 or len(data)+n>MAX_TICKS:raise ValueError("Invalid tick bound.")
            for _ in range(n):
                data.append(tuple(s.out for s in states))
                for s in states:s.tick()
        else:raise ValueError("Unexpected event.")
    return data


def measure(directory):
    prior=(ROOT/"database/source-revision-audits/len-envelope2-host-core-455.json").read_bytes()
    if sha256(prior).hexdigest()!=PRIOR_SHA:raise ValueError("Exact original host receipt differs.")
    prior=json.loads(prior);files=pinned(directory);tables=inventory(files[TABLES]);rows=[]
    for name,events in {**SCENARIOS,**FRESH}.items():
        actual,identity=compile_run(files,events);expected=reference(events,tables)
        if len(actual)!=len(expected):raise ValueError("Exact frame count differs.")
        mismatches=[i for i,(x,y) in enumerate(zip(actual,expected)) if x!=y]
        if name in SCENARIOS:
            old=next(v for v in prior["rows"] if v["scenario"]==name)
            if old["bound_execution"]!=identity:raise ValueError("Original exact host trace changed.")
        rows.append({"scenario":name,"fresh":name in FRESH,"frames":len(actual),"lane_comparisons":2*len(actual),
                     "mismatch_count":len(mismatches),"first_mismatches":[{"frame":i,"actual":actual[i],"reference":expected[i]} for i in mismatches[:12]],
                     "out_of_nominal_12bit_samples":sum(v>4095 for p in actual for v in p),
                     "reference_output_sha256":sha256("".join(f"{a},{b}\n" for a,b in expected).encode()).hexdigest(),
                     "bound_execution":identity})
    correct=reference(FRESH["edge_fast_zero_sustain"],tables)
    wrong=reference(FRESH["edge_fast_zero_sustain"],tables,wrong_log_divisor=True)
    neg=sum(a!=b for a,b in zip(correct,wrong))
    return {"scope":"actual_original_host_core_vs_independent_bounded_integer_reference",
            "prior_host_receipt_sha256":PRIOR_SHA,"rows":rows,
            "negative_control":{"control":"wrong_log_decay_release_divisor","different_frames":neg,"refused":neg>0},
            "AVR_integer_promotion_equivalence_verified":False,"hardware_timing_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory),sort_keys=True,separators=(",",":"),allow_nan=False))
