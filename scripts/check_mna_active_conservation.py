"""Authored ideal/finite feedback current and graph-conservation research."""
from dataclasses import dataclass
from hashlib import sha256
import json
import math
import subprocess

import numpy as np

from circuit2vult.vultgen.linear import LinearCircuitToVult
from circuit2vult.vultgen.linear_kernel import reduce_independent_storage
from scripts import check_mna_reduction as audit
from scripts.check_mna_native_render import render_native
from scripts.report_rc_fidelity import render_filter
from scripts.spice_decks import ac_responses
from scripts.mna_waveform_receipt import peak_witness,waveform_sha


@dataclass(frozen=True)
class Part:
    name:str
    kind:str
    nodes:tuple
    value:float=0.


@dataclass(frozen=True)
class Case:
    name:str
    parts:tuple


VIN=Part("VIN","V",("in","0"))


def ideal(reverse=False):
    parts=(Part("R1","R",("in","a"),10000.),Part("R2","R",("a","b"),10000.),
           Part("C1","C",("a","out"),20e-9),Part("C2","C",("b","0"),5e-9))
    if reverse:
        parts=tuple(Part(p.name,p.kind,p.nodes[::-1],p.value) for p in reversed(parts))
    return Case("ideal_sallen_reverse" if reverse else "ideal_sallen",(VIN,*parts,Part("O1","O",("out","out","b"))))


def finite(name,*,inverting,gain,gbw,rfilt,cfilt,load,rin=10000.,rf=22000.):
    control=("0","inv") if inverting else ("filt","out")
    feedback=(Part("Rin","R",("filt","inv"),rin),Part("Rf","R",("out","inv"),rf)) if inverting else ()
    return Case(name,(VIN,Part("R1","R",("in","filt"),rfilt),Part("C1","C",("filt","0"),cfilt),
                      *feedback,Part("Eraw","E",("raw","0",*control),gain),
                      Part("Rop","R",("raw","pole"),1000.),
                      Part("Cop","C",("pole","0"),gain/(2*math.pi*1000*gbw)),
                      Part("Ebuf","E",("out","0","pole","0"),1.),Part("Rload","R",("out","0"),load)))


# Fixed authored fixtures before execution. All are independent linear two-state
# networks; the finite examples have separate control and load evidence.
POPULATION=(ideal(),ideal(True),
            finite("finite_follower",inverting=False,gain=1000.,gbw=20000.,rfilt=10000.,cfilt=10e-9,load=10000.),
            finite("finite_inverting",inverting=True,gain=1000.,gbw=20000.,rfilt=10000.,cfilt=10e-9,load=10000.),
            finite("finite_follower_holdout",inverting=False,gain=200.,gbw=50000.,rfilt=4700.,cfilt=47e-9,load=6800.),
            finite("finite_inverting_holdout",inverting=True,gain=2000.,gbw=40000.,rfilt=6800.,cfilt=22e-9,
                   load=12000.,rin=4700.,rf=22000.))


def build(case):
    c=LinearCircuitToVult()
    for p in case.parts:
        if p.kind=="O":c.add_ideal_opamp_constraint(p.name,*p.nodes)
        else:
            {"R":c.add_resistor,"C":c.add_capacitor,"V":c.add_vsource,"E":c.add_vcvs}[p.kind](p.name,*p.nodes,p.value)
    return c.build_mna()


def reference_deck(case):
    # The fixture's second representation is a standalone SPICE deck;
    # the independent unit input is added by ac_responses.
    lines=[]
    for p in case.parts:
        if p.kind=="V":continue
        line=p.name+" "+" ".join(p.nodes)
        if p.kind!="O":line+=" "+format(p.value,".17g")
        lines.append(line)
    return ".netlist\n"+"\n".join(lines)+"\n.end\n"


def metrics(residual,limit):
    actual=abs(residual)
    if not np.isfinite(actual).all() or not np.isfinite(limit).all() or np.any(limit<0):
        raise ValueError("Nonfinite active conservation relation.")
    ratio=np.divide(actual,limit,out=np.where(actual==0,0.,np.inf),where=limit>0)
    worst=float(np.max(ratio))
    return {"peak_abs":float(np.max(actual)),"worst_ratio":worst if math.isfinite(worst) else None,
            "passed":bool(np.all(actual<=limit))}


def complex_values(row,key):
    p=np.asarray(row[key],dtype=float)
    if p.shape!=(len(audit.HZ),2) or not np.isfinite(p).all():
        raise ValueError("Incomplete active complex probe.")
    return p[:,0]+1j*p[:,1]


def conservation(case,probes):
    """Check all non-ground KCL, including VIN, and independent constitutive constraints."""
    omega=2*np.pi*audit.FS/np.pi*np.tan(np.pi*audit.HZ/audit.FS)
    nodes=sorted({n for p in case.parts for n in p.nodes if n!="0"})
    zeros=np.zeros(len(omega),complex)
    ones=np.ones(len(omega),complex)
    def values(name,target):
        return complex_values(probes[name],target)
    def voltage(node,target):
        return zeros if node=="0" else ones if node=="in" else values("node:"+node,target)
    def bound(name,target,current=False):
        if target=="reference":return np.zeros(len(omega))
        ref=values(name,"reference")
        if target=="native":
            return (audit.NATIVE_CURRENT_ATOL if current else audit.NATIVE_VOLTAGE_ATOL)+audit.NATIVE_RTOL*abs(ref)
        return (audit.CURRENT_ATOL if current else audit.ATOL)+audit.RTOL*abs(ref)
    def vb(node,target):
        return np.zeros(len(omega)) if node in ("in","0") else bound("node:"+node,target)
    ref_nodes,ref_relation={},{}
    report={}
    for target in ("reference","js","native"):
        residual={n:np.zeros(len(omega),complex) for n in nodes}
        scale={n:np.zeros(len(omega)) for n in nodes}
        budget={n:np.zeros(len(omega)) for n in nodes}
        relations={}
        for p in case.parts:
            a,b=(p.nodes[0],"0") if p.kind=="O" else p.nodes[:2]
            vdiff=voltage(a,target)-voltage(b,target)
            volt_budget=vb(a,target)+vb(b,target)
            relation=None
            if p.kind=="R":
                current=vdiff/p.value
                current_budget=volt_budget/p.value
            elif p.kind=="C":
                n="capacitor:"+p.name
                cap=values(n,target)
                current=1j*omega*p.value*cap
                current_budget=omega*p.value*bound(n,target)
                relation=vdiff-cap
                relation_budget=volt_budget+bound(n,target)
                relation_scale=abs(voltage(a,target))+abs(voltage(b,target))+abs(cap)
            else:
                n="voltage_branch:"+p.name
                current=values(n,target)
                current_budget=bound(n,target,current=True)
                if p.kind=="V":
                    relation=vdiff-ones
                    relation_budget=volt_budget
                    relation_scale=abs(vdiff)+1.
                elif p.kind=="E":
                    cp,cn=p.nodes[2:]
                    control=voltage(cp,target)-voltage(cn,target)
                    relation=vdiff-p.value*control
                    relation_budget=volt_budget+abs(p.value)*(vb(cp,target)+vb(cn,target))
                    relation_scale=abs(vdiff)+abs(p.value)*(abs(voltage(cp,target))+abs(voltage(cn,target)))
                elif p.kind=="O":
                    _,minus,plus=p.nodes
                    relation=voltage(plus,target)-voltage(minus,target)
                    relation_budget=vb(plus,target)+vb(minus,target)
                    relation_scale=abs(voltage(plus,target))+abs(voltage(minus,target))
                else:raise ValueError("Unsupported active fixture component.")
            for node,sign in ((a,1),(b,-1)):
                if node in residual:
                    residual[node]+=sign*current;scale[node]+=abs(current);budget[node]+=current_budget
            if relation is not None:
                if target=="reference":
                    ref_relation[n]=abs(relation)
                    limit=audit.ATOL+audit.RTOL*relation_scale
                else:
                    limit=ref_relation[n]+relation_budget
                relations[n]=metrics(relation,limit)
        if target=="reference":
            ref_nodes={n:abs(v) for n,v in residual.items()}
        kcl={n:metrics(residual[n],audit.CURRENT_ATOL+audit.RTOL*scale[n] if target=="reference"
                       else ref_nodes[n]+budget[n]) for n in nodes}
        report[target]={"kcl":kcl,"relations":relations,
                        "passed":all(v["passed"] for v in [*kcl.values(),*relations.values()])}
    return report


def evaluate(case,*,equilibrate=False,two_word=False,ordered=False):
    if ordered and not two_word:
        raise ValueError("Ordered pair source requires explicit two-word mode.")
    if two_word and not equilibrate:
        raise ValueError("Two-word active experiment requires explicit equilibration.")
    model=build(case)
    deck=reference_deck(case)
    mapped=audit.FS/np.pi*np.tan(np.pi*audit.HZ/audit.FS)
    nodes=tuple(n for n in model.node_map if n not in ("0","GND","in"))
    branches=model.voltage_branches
    # O ideal constraint uses the independently measured high-gain proxy E.
    ref_names=tuple(("E"+b.name if b.kind=="O" else b.name) for b in branches)
    measured=np.array(ac_responses({case.name:deck},mapped,probes=nodes,voltage_current_probes=ref_names)[case.name])
    require_shape=(len(mapped),len(nodes)+len(branches))
    if measured.shape!=require_shape:raise ValueError("Missing active reference vectors.")
    refs={name:measured[:,i] for i,name in enumerate(nodes)}
    refs.update({"0":np.zeros(len(mapped),complex),"in":np.ones(len(mapped),complex)})
    targets=[("node:"+n,n,"node",refs[n],False) for n in nodes]
    index={i:n for n,i in model.node_map.items() if n!="GND"}
    for b in model.capacitor_branches:
        targets.append(("capacitor:"+b.name,b.name,"capacitor",refs[index[b.positive]]-refs[index[b.negative]],False))
    for i,b in enumerate(branches):
        targets.append(("voltage_branch:"+b.name,b.name,"voltage_branch",measured[:,len(nodes)+i],True))
    u=np.zeros(audit.SAMPLES);u[0]=1.
    basis=np.exp(-2j*np.pi*audit.HZ[:,None]*np.arange(len(u))/audit.FS)
    probes={}
    pairs=lambda x:[[float(v.real),float(v.imag)] for v in x]
    for label,name,kind,ref,current in targets:
        diagnostics={}
        kernel=audit.reduce_independent_storage(model,name,probe=kind,equilibrate=equilibrate,diagnostics=diagnostics)
        if two_word:
            from circuit2vult.vultgen.linear_two_word import two_word_source
            source=two_word_source(kernel,ordered=ordered)
        else:
            source=kernel.source()
        js,js_hash=audit.render_filter(source,u)
        cpp_decimal,identity=audit.render_native(source,u)
        # Ten significant decimal digits round-trip a binary32 host sample.
        cpp=cpp_decimal.astype(np.float32).astype(float)
        js_freq,cpp_freq=basis@js,basis@cpp
        js_ok=(audit.compare(js_freq,ref,current=current)["passed"] and abs(js[-1])<=1e-10)
        native_error=float(np.max(abs(cpp-js)))
        limit=audit.NATIVE_WAVEFORM_A if current else audit.NATIVE_WAVEFORM_V
        rounded=js.astype(np.float32).astype(float)
        unit="A/V" if current else "V/V"
        nearest=peak_witness(js,rounded,unit=unit)
        native_witness=peak_witness(js,cpp,unit=unit)
        floor=nearest["peak_abs"]
        native_ok=(np.allclose(cpp_freq,ref,atol=audit.NATIVE_CURRENT_ATOL if current else audit.NATIVE_VOLTAGE_ATOL,
                               rtol=audit.NATIVE_RTOL) and native_error<=limit and abs(cpp[-1])<=1e-8)
        probes[label]={"unit":"A/V" if current else "V/V","reference":pairs(ref),"js":pairs(js_freq),"native":pairs(cpp_freq),
                       "source_sha256":sha256(source.encode()).hexdigest(),"js_sha256":js_hash,"native_identity":identity,
                       "js_peak_error":float(np.max(abs(js_freq-ref))),"native_peak_error":float(np.max(abs(cpp_freq-ref))),
                       "native_waveform_delta":native_error,"native_waveform_limit":limit,"float32_output_floor":floor,
                       "js_passed":bool(js_ok),"native_passed":bool(native_ok),
                       "native_waveform_witness":native_witness,"float32_floor_witness":nearest,
                       "js_terminal":float(js[-1]),"native_terminal":float(cpp[-1]),
                       **({"algebraic_equilibration":diagnostics} if equilibrate else {})}
    relations=conservation(case,probes)
    complete=all(v["js_passed"] and v["native_passed"] for v in probes.values()) and all(r["passed"] for r in relations.values())
    return {"name":case.name,"status":"passed" if complete else "incomplete","netlist":deck,
            "probes":probes,"conservation":relations,
            "netlist_sha256":sha256(deck.encode()).hexdigest(),"input_sha256":waveform_sha(u),
            "sample_rate":audit.FS,"samples":audit.SAMPLES,"frequency_hz":audit.HZ.tolist(),"reference_kind":"finite-gain proxy" if "ideal" in case.name else
            ("explicit passive RC network" if all(p.kind in ("R","C","V") for p in case.parts) else "explicit finite VCVS network")}


def run():
    rows=[]
    for case in POPULATION:
        try:rows.append(evaluate(case))
        except (ValueError,OSError,RuntimeError,subprocess.SubprocessError) as exc:
            rows.append({"name":case.name,"status":"blocked","reason":str(exc)})
    return {"scope":"offline active voltage-branch probes; no new export profile",
            "status":"passed" if len(rows)==len(POPULATION) and all(r["status"]=="passed" for r in rows) else "incomplete",
            "population":len(rows),"cases":rows}


def main():
    result=run()
    print(json.dumps(result,indent=2,allow_nan=False))
    raise SystemExit(0 if result["status"]=="passed" else 1)


if __name__=="__main__":
    main()
