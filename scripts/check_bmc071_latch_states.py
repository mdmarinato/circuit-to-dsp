"""Settled Boolean NOR latch possible-state diagnostic; no invented release priority."""
import itertools
import json
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
# Masks represent a set of (Q,Qbar) bit pairs; bit 0=00,1=01,2=10,3=11.
OFF=2
ON=4
FORBIDDEN=1
UNKNOWN=OFF|ON
INITIALS=(OFF,ON,UNKNOWN)
INPUTS=((0,0),(0,1),(1,0),(1,1))
def advance(mask,s,r):
    if s not in (0,1)or r not in (0,1)or mask not in (OFF,ON,FORBIDDEN,UNKNOWN):
        raise ValueError("Unqualified latch input or state")
    if s and r:return FORBIDDEN
    if s:return ON
    if r:return OFF
    return UNKNOWN if mask==FORBIDDEN else mask
def fixed_points(s,r):
    return {(q,qb)for q,qb in itertools.product((0,1),repeat=2)
            if q==int(not(r or qb)) and qb==int(not(s or q))}
def oracle(mask,s,r):
    stable=fixed_points(s,r)
    if s==r==0:
        previous={(i>>1,i&1)for i in range(4)if mask&(1<<i)}
        # If the prior pair was not a stable state for this input,
        # either stable outcome remains possible under unknown release ordering.
        if previous<=stable:stable=previous
    return sum(1<<(2*q+qb)for q,qb in stable)
def measure():
    rows=[]
    for init in INITIALS:
        digest=sha256();count=0;matches=0;ambiguous=0;forbidden=0
        for seq in itertools.product(INPUTS,repeat=6):
            a=b=init
            for s,r in seq:
                a=advance(a,s,r);b=oracle(b,s,r);count+=1;matches+=a==b
                ambiguous+=a==UNKNOWN;forbidden+=a==FORBIDDEN
                digest.update(bytes((a,)))
        rows.append({"initial_possible_state_mask":init,"sequences":4**6,"decisions":count,"matches":matches,
                     "unknown_decisions":ambiguous,"simultaneous_high_both_low_decisions":forbidden,"trace_sha256":digest.hexdigest()})
    # Both source latch instances have independent Boolean state; exhaust
    # all paired input sequences across four time steps.
    digest=sha256();joint_count=0;joint_matches=0;both_unknown=0
    for seq in itertools.product(itertools.product(INPUTS,repeat=2),repeat=4):
        a=[UNKNOWN,UNKNOWN];b=[UNKNOWN,UNKNOWN]
        for pair in seq:
            for j,(s,r)in enumerate(pair):
                a[j]=advance(a[j],s,r);b[j]=oracle(b[j],s,r)
            joint_count+=2;joint_matches+=sum(x==y for x,y in zip(a,b));both_unknown+=a==[UNKNOWN,UNKNOWN];digest.update(bytes(a))
    return {"scope":"BMC071_source_dual_cross_coupled_NOR_settled_Boolean_possible_states",
            "mask_representation":{"both_low_forbidden":FORBIDDEN,"known_off":OFF,"known_on":ON,"unresolved_stable_outcomes":UNKNOWN},
            "single_latch_rows":rows,"joint_initial":"unknown_both","joint_sequences":16**4,
            "joint_decisions":joint_count,"joint_matches":joint_matches,"joint_both_unknown_steps":both_unknown,
            "joint_trace_sha256":digest.hexdigest(),"actual_powerup_state_release_order_metastability_and_timing_qualified":False,
            "whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
