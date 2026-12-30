"""Preregistered, offline qualification of a numerical Sallen-Key source migration.

Neither choice changes the supported graph or default generated source. Only
the same original checked product can establish eligibility; every eligible
case must pass the separate candidate gates before considering migration.
"""
from decimal import Decimal, localcontext
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

import numpy as np

from circuit2dsp.circuit_graph import to_netlist
from circuit2dsp.kicad_spice import read_uploaded_netlist
from circuit2dsp.second_order import experimental_sallen_key_delta_source, SecondOrderPrecisionError
from circuit2vult.automatic import convert
from circuit2vult.validate import compare_filter, UnverifiedBlock
from scripts.check_mna_native_render import COMPILER,render_native,series_nonimpulse_stimulus
from scripts.check_mna_reduction import FS,NATIVE_WAVEFORM_V,NATIVE_VOLTAGE_ATOL,NATIVE_RTOL,HZ
from scripts.check_mna_sallen_key import STRATA,SLOW,Stratum,deck
from scripts.report_rc_fidelity import render_filter
from scripts.spice_decks import ac_responses


# Freeze before executing; not a search for passing examples.
# Positive fixtures deliberately span distinct cutoff/damping regimes,
# including cases outside the bounded experiment's MNA pole margin.
NOVEL=(
    Stratum("slow_overdamped",100000.,100000.,10e-9,100e-9,("100k","100k","10n","100n")),
    Stratum("slow_underdamped",47000.,47000.,220e-9,4.7e-9,("47k","47k","220n","4.7n")),
    Stratum("mid_overdamped",10000.,10000.,2.2e-9,47e-9,("10k","10k","2.2n","47n")),
    Stratum("mid_high_q",10000.,10000.,100e-9,1e-9,("10k","10k","100n","1n")),
    Stratum("ratio_r_47",1000.,47000.,47e-9,4.7e-9,("1k","47k","47n","4.7n")),
    Stratum("ratio_r_47_swapped",47000.,1000.,47e-9,4.7e-9,("47k","1k","47n","4.7n")),
    Stratum("fast_overdamped",1000.,1000.,1e-9,10e-9,("1k","1k","1n","10n")),
    Stratum("fast_high_q",1000.,1000.,10e-9,100e-12,("1k","1k","10n","100p")),
    Stratum("above_nyquist",1000.,1000.,100e-12,100e-12,("1k","1k","100p","100p")),
    Stratum("high_corner_low_q",1000.,2200.,470e-12,10e-9,("1k","2.2k","470p","10n")),
    Stratum("near_repeated_pole",22000.,22000.,10e-9,10e-9,("22k","22k","10n","10n")),
    Stratum("scaled_impedance",100000.,100000.,2e-9,500e-12,("100k","100k","2n","500p")),
)
POPULATION=tuple((s,False) for s in (*STRATA,*NOVEL))+((STRATA[0],True),(NOVEL[8],True))
JS_LIMIT=1e-10
NATIVE_LIMIT=NATIVE_WAVEFORM_V
SAMPLES=65536
TAIL=256
ROOT=Path(__file__).resolve().parents[1]


def migration_stimulus():
    """Bounded dyadic levels, alternating input, noise, and long silence."""
    x=np.zeros(SAMPLES,dtype=np.float64)
    x[32:8192]=.125
    x[8192:16384]=-.125
    x[16384:20480:2]=.125
    x[16385:20480:2]=-.125
    x[20480:24576]=series_nonimpulse_stimulus()
    x[24576:32768]=.0625
    return x


def decimal_reference(case,values,precision=64):
    """Independent high-precision direct difference equation, no state transform."""
    with localcontext() as ctx:
        ctx.prec=precision
        r1,r2,c1,c2=(Decimal(str(v)) for v in (case.r1,case.r2,case.c1,case.c2))
        k=Decimal(2*FS)
        p=(r1+r2)*c2*k
        q=r1*r2*c1*c2*k*k
        d=1+p+q
        b=1/d
        a1=(2-2*q)/d
        a2=(1-p+q)/d
        x1=x2=y1=y2=Decimal(0)
        trace=np.empty(len(values))
        for i,sample in enumerate(values):
            x=Decimal.from_float(float(sample))
            y=b*(x+2*x1+x2)-a1*y1-a2*y2
            trace[i]=float(y)
            x2,x1=x1,x
            y2,y1=y1,y
    return trace


def peak(a,b):
    if a.shape!=b.shape or not np.isfinite(a).all() or not np.isfinite(b).all():
        raise ValueError("Incomplete or nonfinite migration waveform.")
    return float(np.max(abs(a-b)))


NATIVE_WRAPPER = r"""
#include <cmath>
#include <cstdio>
#include "circuit.h"
int main() {
    Circuit_filter_sample_type filter;
    Circuit_process_type channel, silent, fresh;
    Circuit_filter_sample_init(filter);
    Circuit_process_init(channel);
    Circuit_process_init(silent);
    Circuit_noteOn(60,64,0);
    Circuit_noteOff(60,0);
    Circuit_controlChange(1,32,0);
    unsigned state=0x1a2b3c4d;
    for (int i=0; i<4096; ++i) {
        state=1664525u*state+1013904223u;
        float x=float(int(state>>16)-32768)/262144.f;
        float y=Circuit_process(channel,x);
        if (!std::isfinite(y) || y!=Circuit_filter_sample(filter,x,1.f)
                              || Circuit_process(silent,0.f)!=0.f) return 1;
    }
    Circuit_process_init(channel);
    Circuit_process_init(fresh);
    for (int i=0; i<4096; ++i) {
        float x=i==0?1.f:0.f;
        if (Circuit_process(channel,x)!=Circuit_process(fresh,x)) return 2;
    }
    std::printf("%zu %zu\n",sizeof(Circuit_filter_sample_type),sizeof(Circuit_process_type));
}
"""


def native_context_receipt(source):
    """Measure the compiled states and exercise the public native process ABI.

    This is a standalone wrapper/renderer check, not a DAW host test.
    """
    compiler=shutil.which("c++")
    if compiler is None:
        raise ValueError("Native context measurement needs C++.")
    with TemporaryDirectory(prefix="c2d-sallen-context-") as tmp:
        folder=Path(tmp)
        (folder/"Circuit.vult").write_text(source)
        subprocess.run([str(COMPILER),"-samplerate","48000","-ccode","-o","circuit","Circuit.vult"],
                       cwd=folder,check=True,timeout=30,capture_output=True)
        (folder/"wrapper.cpp").write_text(NATIVE_WRAPPER)
        subprocess.run([compiler,"-std=c++17","-O2","-ffp-contract=off",
                        "-I",str(ROOT/"plugins"),"wrapper.cpp","circuit.cpp","-o","measure"],
                       cwd=folder,check=True,timeout=30,capture_output=True)
        filter_size,process_size=map(int,subprocess.check_output(
            ["./measure"],cwd=folder,text=True,timeout=10).split())
        return {"filter_context_bytes":filter_size,"process_context_bytes":process_size,
                "wrapper_passed":True,"harness_sha256":sha256(NATIVE_WRAPPER.encode()).hexdigest(),
                "generated_cpp_sha256":sha256((folder/"circuit.cpp").read_bytes()).hexdigest(),
                "generated_header_sha256":sha256((folder/"circuit.h").read_bytes()).hexdigest()}


def baseline(data,graph):
    with TemporaryDirectory(prefix="c2d-sallen-migration-") as tmp:
        path,out=Path(tmp)/"owned.cir",Path(tmp)/"out"
        path.write_bytes(data)
        try:
            report=convert(path,out)
        except (ValueError,UnverifiedBlock) as exc:
            if out.exists():
                raise ValueError("Failed baseline left output.") from exc
            # An intentional refusal is distinct from a missing tool.
            if "measurable tail" in str(exc) or isinstance(exc,SecondOrderPrecisionError):
                return None,{"status":"guarded","reason":str(exc)}
            raise
        if report["input_sha256"]!=sha256(data).hexdigest():
            raise ValueError("Original export input identity differs.")
        if report["status"]=="failed" and not out.exists():
            return None,{"status":"guarded","reason":"Original measured comparison failed.",
                         "measurement":report["measurement"]["errors"]}
        if (report["status"]!="passed" or
                (out/"circuit.cir").read_text()!=to_netlist(graph)):
            raise ValueError("Original export did not pass or graph differs.")
        return (out/"Circuit.vult").read_text(),{"status":"passed"}


def evaluate(case,*,reverse=False,source_factory=None):
    name=case.name+("-reversed" if reverse else "")
    data=deck(case,reverse=reverse)
    row={"name":name,"input_sha256":sha256(data).hexdigest(),"values":list(case.literals)}
    graph=read_uploaded_netlist(data)
    old,old_gate=baseline(data,graph)
    row["baseline"]=old_gate
    if old is None:
        return {**row,"status":"original_guarded","candidate_passed":False}
    try:
        if source_factory is None:
            return qualify_candidate(case,data,graph,old,row)
        return qualify_candidate(case,data,graph,old,row,source_factory=source_factory)
    except (ValueError,OSError,RuntimeError,subprocess.SubprocessError,UnverifiedBlock) as exc:
        return {**row,"status":"blocked","reason":str(exc),"candidate_passed":False}


def qualify_candidate(case,data,graph,old,row,*,source_factory=experimental_sallen_key_delta_source):
    source=source_factory(graph)
    normalized=to_netlist(graph)
    gate=compare_filter(row["name"],normalized,source)
    if (gate.detalhes.get("source_sha256")!=sha256(source.encode()).hexdigest() or
            gate.detalhes.get("netlist_sha256")!=sha256(normalized.encode()).hexdigest()):
        raise ValueError("Candidate comparison source or netlist identity differs.")
    values=migration_stimulus()
    reference=decimal_reference(case,values)
    check=decimal_reference(case,values,96)
    convergence=peak(reference,check)
    old_js,_=render_filter(old,values)
    old_native,old_identity=render_native(old,values)
    js,js_hash=render_filter(source,values)
    native,identity=render_native(source,values)
    # Use the same finite impulse length that passed the ordinary comparison;
    # the stronger native checks inspect it without changing AC tolerances.
    impulse=np.zeros(gate.detalhes["samples"]);impulse[0]=1.
    impulse_js,_=render_filter(source,impulse)
    impulse_cpp,impulse_identity=render_native(source,impulse)
    if identity["generated_cpp_sha256"]!=impulse_identity["generated_cpp_sha256"]:
        raise ValueError("Native source identity differs between stimuli.")
    mapped=FS/np.pi*np.tan(np.pi*HZ/FS)
    proxy=np.array(ac_responses({"owned":data.decode()},mapped)["owned"])
    basis=np.exp(-2j*np.pi*HZ[:,None]*np.arange(len(impulse))/FS)
    metrics={
        "reference_precision_convergence_v":convergence,
        "original_js_vs_reference_v":peak(old_js,reference),
        "original_native_vs_js_v":peak(old_native,old_js),
        "candidate_js_vs_reference_v":peak(js,reference),
        "candidate_native_vs_js_v":peak(native,js),
        "candidate_vs_original_js_v":peak(js,old_js),
        "candidate_native_impulse_vs_js_v":peak(impulse_cpp,impulse_js),
        "candidate_native_vs_proxy_v_per_v":peak(basis@impulse_cpp,proxy),
        "reference_tail_v":float(np.max(abs(reference[-TAIL:]))),
        "candidate_js_tail_v":float(np.max(abs(js[-TAIL:]))),
        "candidate_native_tail_v":float(np.max(abs(native[-TAIL:]))),
        "candidate_native_impulse_tail_v":float(np.max(abs(impulse_cpp[-TAIL:]))),
    }
    result=(gate.passou and convergence<=1e-14
            and metrics["candidate_js_vs_reference_v"]<=JS_LIMIT
            and metrics["candidate_native_vs_js_v"]<=NATIVE_LIMIT
            and metrics["candidate_native_impulse_vs_js_v"]<=NATIVE_LIMIT
            and metrics["reference_tail_v"]<=1e-10
            and metrics["candidate_js_tail_v"]<=1e-10
            and metrics["candidate_native_tail_v"]<=NATIVE_LIMIT
            and metrics["candidate_native_impulse_tail_v"]<=1e-8
            and np.allclose(basis@impulse_cpp,proxy,atol=NATIVE_VOLTAGE_ATOL,rtol=NATIVE_RTOL))
    original_wrapper=native_context_receipt(old)
    candidate_wrapper=native_context_receipt(source)
    for wrapper,target in ((original_wrapper,old_identity),(candidate_wrapper,identity)):
        if any(wrapper[k]!=target[k] for k in ("generated_cpp_sha256","generated_header_sha256")):
            raise ValueError("Native process wrapper source identity differs from waveform.")
    return {**row,"status":"passed" if result else "failed","candidate_passed":bool(result),
            "ordinary_candidate_gate":bool(gate.passou),"metrics":metrics,
            "old_native_identity":old_identity,"candidate_native_identity":identity,
            "candidate_js_sha256":js_hash,"impulse_samples":len(impulse),
            "candidate_source_sha256":sha256(source.encode()).hexdigest(),
            "original_source_sha256":sha256(old.encode()).hexdigest(),
            "stimulus_sha256":sha256(values.astype("<f8").tobytes()).hexdigest(),
            "candidate_measurement":gate.detalhes,
            "original_context_bytes":original_wrapper["filter_context_bytes"],
            "candidate_context_bytes":candidate_wrapper["filter_context_bytes"],
            "original_wrapper":original_wrapper,"candidate_wrapper":candidate_wrapper}


def controls():
    rows=[]
    for name,data in (("wrong_feedback",deck(STRATA[0],broken=True)),
                      ("near_static",deck(SLOW)),
                      ("rounding_boundary",deck(Stratum("boundary",1e9,1e9,1e-6,1e-6,
                                                       ("1g","1g","1u","1u"))))):
        with TemporaryDirectory(prefix="c2d-sallen-control-") as tmp:
            path,out=Path(tmp)/"owned.cir",Path(tmp)/"out"
            path.write_bytes(data)
            try:
                convert(path,out)
            except (ValueError,UnverifiedBlock) as exc:
                reason=str(exc)
                expected={"wrong_feedback":"unity-gain follower","near_static":"measurable tail",
                          "rounding_boundary":"float32 coefficient rounding"}[name]
                rows.append({"name":name,"status":"guarded" if expected in reason and not out.exists() else "blocked",
                             "reason":reason,"destination_exists":out.exists()})
            else:
                rows.append({"name":name,"status":"failed","destination_exists":out.exists()})
    return rows


def run():
    rows=[]
    for case,reverse in POPULATION:
        try:
            rows.append(evaluate(case,reverse=reverse))
        except (ValueError,OSError,RuntimeError,subprocess.SubprocessError,UnverifiedBlock) as exc:
            rows.append({"name":case.name+("-reversed" if reverse else ""),
                         "status":"blocked","reason":str(exc),"candidate_passed":False})
    return summarize(rows,controls(),scope="offline preregistered numerical migration study; default untouched")


def summarize(rows,guard,*,scope):
    # A guarded original does not qualify the candidate, but does not
    # widen the existing scope. Unknown errors and zero eligible cases
    # cannot yield a passing migration study.
    eligible=[r for r in rows if r.get("baseline",{}).get("status")=="passed"]
    qualified=sum(r["candidate_passed"] for r in eligible)
    complete=(bool(eligible) and qualified==len(eligible)
              and all(r["status"] in ("passed","original_guarded") for r in rows)
              and all(r["status"]=="guarded" for r in guard))
    return {"scope":scope,
            "status":"passed" if complete else "incomplete","population":len(rows),
            "eligible":len(eligible),"qualified":qualified,"cases":rows,"controls":guard,
            "limits":{"js_v":JS_LIMIT,"native_v":NATIVE_LIMIT},
            "stimulus_sha256":sha256(migration_stimulus().astype("<f8").tobytes()).hexdigest()}


def main():
    report=run()
    print(json.dumps(report,indent=2,allow_nan=False))
    raise SystemExit(0 if report["status"]=="passed" else 1)


if __name__=="__main__":
    main()
