"""Actual shared output tuples with the wider frozen exact-bit policy."""
import argparse
import json
from pathlib import Path
import subprocess

import numpy as np

from scripts import check_native_bits_policy as policy
from scripts import check_native_holdout_bits as bits
from scripts import check_native_holdout_spectral_attribution as attribution
from scripts import check_native_shared_observations as shared
from scripts import check_native_polyphase_host as native
from scripts import check_native_quantization_feedback as feedback
from scripts import check_nominal_rate_fidelity as rates
from scripts import check_oversampled_host_fidelity as direct
from scripts import check_polyphase_host_fidelity as poly

WIDER_SHA="7f1ee06e9a161722528bfb7a0a9875503a934aea39eebb08c370518b98b1f115"


def shared_bit_harness(factor,count,strategy):
    if strategy not in policy.STRATEGIES:
        raise ValueError("Unknown frozen shared strategy.")
    body=shared.shared_harness(factor,count)
    body=feedback.replace_once(body,"#include <cstring>","#include <cstring>\n#include <cstdint>\n#include <cinttypes>")
    body=feedback.replace_once(body,"std::array<float,N> process(float x) {",
      "std::array<float,N> process(float x, std::array<double,N>& preout) {")
    body=feedback.replace_once(body,"    std::array<float,N> result{};","    preout=out;\n    std::array<float,N> result{};")
    if strategy=="policy":
        body=feedback.replace_once(body,"      const double adjusted_output=out[c]+output_residual[c];",
          "      double adjusted_output=out[c];\n      if(c==0) adjusted_output-=output_residual[c];\n      else adjusted_output+=output_residual[c];")
    body=feedback.replace_once(body,"    auto y=host.process(x);","    std::array<double,N> d{};\n    auto y=host.process(x,d);")
    return feedback.replace_once(body,'      std::printf(c==N-1?"%.10g\\n":"%.10g ",y[c]);',
       '      static_assert(sizeof(float)==sizeof(uint32_t), "Expected binary32");\n'
       '      uint32_t b=0;\n      std::memcpy(&b,&y[c],sizeof(b));\n'
       '      std::printf(c==N-1?"%.10g %.17g %08" PRIx32 "\\n":"%.10g %.17g %08" PRIx32 " ",y[c],d[c],b);')


def decode_shared(raw,frames,count):
    rows=raw.splitlines()
    if len(rows)!=frames:raise ValueError("Incomplete shared frames.")
    lanes=[[] for _ in range(count)]
    for row in rows:
        fields=row.split()
        if len(fields)!=3*count:raise ValueError("Incomplete shared scalar fields.")
        for i in range(count):lanes[i].append(" ".join(fields[3*i:3*i+3]))
    return [bits.decode_capture("\n".join(lane),frames) for lane in lanes]


def capture(exe,x,factor,count,blocks=None,reset=False):
    x=poly.finite_vector(x)
    if len(x)>32768:raise ValueError("Frozen shared capture too long.")
    tokens=[];offset=0
    for length in direct.checked_blocks(len(x),blocks):
        tokens.append("!" if reset else "|")
        tokens.extend(format(v,".17g") for v in x[offset:offset+length]);offset+=length
    p=subprocess.run([str(exe)],input="\n".join(tokens)+"\n",text=True,capture_output=True,timeout=60)
    if p.returncode or p.stderr.strip()!=f"calls {len(x)*factor}":raise ValueError("Shared kernel call witness changed.")
    return decode_shared(p.stdout,len(x),count)


def equal_capture(one,two):
    return all(np.array_equal(a,b) for row1,row2 in zip(one,two,strict=True) for a,b in zip(row1,row2,strict=True))


def load_wider(development,reference,holdout,tail,bit_path,wider):
    dev,ref,held,ext,_=policy.load_prior(development,reference,holdout,tail,bit_path)
    w=attribution.exact_report(wider,WIDER_SHA)
    if w["status"]!="measured" or len(w["rows"])!=28:
        raise ValueError("Incomplete wider scalar capture.")
    rows=[]
    for n,c,old,alt in zip(w["rows"],policy.rates.population()+policy.holdout.population(),
                          dev+held,ref+[None]*len(held),strict=True):
        if n["network"]!=c.name or n["selection"]!=old["selection"] or [x["output"] for x in n["outputs"]]!=list(c.outputs):
            raise ValueError("Frozen wider policy identity differs.")
        if (n["status"]=="guarded")!=(c.name in policy.GUARDED):
            raise ValueError("Frozen wider guard status differs.")
        rows.append((c,n,old,alt,ext.get(c.name)))
    return rows


def measure(case,previous,old,alt,ext):
    if previous["status"]=="guarded":
        return {"network":case.name,"status":"guarded","outputs":previous["outputs"]}
    rate,mode=old["selection"];factor=rate//48000;count=len(case.outputs)
    if case.outputs[0]!="C":raise ValueError("Unexpected frozen capacitor lane.")
    x=np.zeros(direct.IMPULSE_SAMPLES);x[0]=1.
    inputs={"impulse":x,"nonimpulse":direct.series_nonimpulse_stimulus()}
    if ext:
        xx=np.zeros(32768);xx[0]=1.;inputs["extended"]=xx
    source=shared.shared_source(case,rate,mode)
    jss={};reference={};compiler=None
    for kind,x in inputs.items():
        measured,ch=shared.shared_js_render(source,x,factor,count)
        if compiler is not None and ch!=compiler:raise ValueError("Shared compiled JS identity changed.")
        compiler=ch;jss[kind]=measured;reference[kind]={}
        for i,o in enumerate(case.outputs):
            old_o=old["outputs"][i]
            old_r=old_o["result"] if alt else old_o["original"]["result"]
            stable=alt["outputs"][i]["stimuli"] if alt else old_o["alternative"]
            prior_kind="impulse" if kind=="extended" else kind
            refs={k:v for k,v in (("C",old_r[prior_kind]["js_sha256"]),("J",old_r[prior_kind]["original_js_sha256"]),
                                  ("S",next(s["S_sha256"] for s in stable if s["stimulus"]==prior_kind)))}
            if kind=="extended":refs={k:ext["outputs"][i]["raw_hashes"][k] for k in refs}
            stable_source=policy.independent.reference_source(case,o,rate) if alt else policy.holdout.reference_source(case,o,rate,mode)
            j,_=native.js_render(rates.diagnostic_source(case,o,rate,mode),x,factor)
            s,_=native.js_render(stable_source,x,factor)
            traces={"C":measured[i],"J":j,"S":s}
            if any(direct.trace_hash(v)!=refs[k] for k,v in traces.items()):
                raise ValueError("Compiled shared candidate or scalar reference trace differs.")
            reference[kind][o]=traces
    results={};baseline=None;ident0=None
    for strategy in policy.STRATEGIES:
        with native.native_executable(source,rate,harness=shared_bit_harness(factor,count,strategy)) as (exe,identity):
            if ident0 is not None and any(identity[k]!=ident0[k] for k in ("source_sha256","generated_cpp_sha256","generated_header_sha256","compiler")):
                raise ValueError("Shared native upstream identity changed.")
            if ident0 is None:ident0=identity
            raw={k:capture(exe,x,factor,count) for k,x in inputs.items()}
            x=inputs["nonimpulse"];blocks=direct.partition(len(x))
            part=capture(exe,x,factor,count,blocks);fresh=capture(exe,x,factor,count);negative=capture(exe,x,factor,count,blocks,True)
        if not equal_capture(raw["nonimpulse"],part) or not equal_capture(raw["nonimpulse"],fresh):
            raise ValueError("Shared partition/fresh capture differs.")
        if strategy=="baseline":baseline=raw
        outputs=[];sum_traces={}
        for i,o in enumerate(case.outputs):
            variant=policy.choice(o,strategy)
            p=previous["outputs"][i]["variants"][variant]
            stimuli={};sum_traces[o]={}
            for k,lanes in raw.items():
                a,d,e,b=lanes[i]
                expected=p["stimuli"][k]["witnesses"]
                witness=policy.compare_witness(a,d,e,b,expected)
                if not np.array_equal(d,baseline[k][i][1]):raise ValueError("Shared pre-output sums differ across strategies.")
                bits.require_replay(variant,d,b)
                permuted=bits.bits_hash(lanes[(i+1)%count][3])!=expected["bits_le_sha256"]
                sign_corrupt=b.copy();sign_corrupt[int(np.argmax(abs(e)))]^=np.uint32(0x80000000)
                sign_refused=bits.bits_hash(sign_corrupt)!=expected["bits_le_sha256"]
                if not permuted or not sign_refused:raise ValueError("Shared lane identity negative escaped detection.")
                stimuli[k]={"witnesses":witness,"candidate_sha256":direct.trace_hash(reference[k][o]["C"]),
                            "permuted_refused":permuted,"sign_refused":sign_refused,
                            "bit_negative":bits.corrupted_bits_control(variant,a,d,b)}
                sum_traces[o][k]={**reference[k][o],"N":e}
            delta=poly.peak(raw["nonimpulse"][i][2],negative[i][2])
            decimal_delta=poly.peak(raw["nonimpulse"][i][0],negative[i][0])
            if delta!=p["state"]["exact_negative_difference"] or decimal_delta!=p["state"]["decimal_negative_difference"]:
                raise ValueError("Shared scalar reset witness differs.")
            outputs.append({"output":o,"variant":variant,"stimuli":stimuli,
                "partition_equal":True,"fresh_equal":True,"exact_negative_difference":delta,
                "scalar_qualified":p["qualified"],"scalar_extended_qualified":p["extended_qualified"]})
        cons={k:policy.sum_witness(sum_traces,case.outputs,k,rate) for k in inputs}
        if cons!=previous["strategies"][strategy]["conservation"]:
            raise ValueError("Shared scalar conservation witness differs.")
        calls={k:len(x)*factor for k,x in inputs.items()}
        results[strategy]={"identity":identity,"outputs":outputs,"conservation":cons,
            "scalar_qualified":previous["strategies"][strategy]["qualified"],
            "scalar_extended_qualified":previous["strategies"][strategy]["extended_qualified"],
            "calls":calls,"scalar_calls":{k:n*count for k,n in calls.items()}}
    return {"network":case.name,"status":"measured","selection":old["selection"],"js_compiler_sha256":compiler,
            "strategies":results,"structural_fir_multiplies_per_base_frame":
            {"scalar":2*count*len(direct.taps(factor)),"shared":(count+1)*len(direct.taps(factor))}}


def run(development,reference,old,tail,bit_path,wider):
    rows=[]
    for c,n,prior,alt,ext in load_wider(development,reference,old,tail,bit_path,wider):
        try:r=measure(c,n,prior,alt,ext)
        except (ValueError,RuntimeError,OSError,subprocess.SubprocessError,np.linalg.LinAlgError) as exc:
            r={"network":c.name,"status":"blocked","reason":str(exc)}
        rows.append(r)
    return {"scope":"shared exact-bit policy standalone; scalar dispositions unchanged",
            "wider_sha256":WIDER_SHA,"status":"measured" if all(r["status"] in ("measured","guarded") for r in rows) else "incomplete","rows":rows}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ("development","reference","old","tail","bits","wider"):p.add_argument("--"+arg,required=True,type=Path)
    a=p.parse_args();r=run(a.development,a.reference,a.old,a.tail,a.bits,a.wider)
    print(json.dumps(r,indent=2,allow_nan=False))
    raise SystemExit(0 if r["status"]=="measured" else 1)
