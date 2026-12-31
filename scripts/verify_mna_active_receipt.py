"""Reconcile fixed active-study evidence without promoting incomplete results."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts import check_mna_active_conservation as active
from scripts import check_mna_equilibrated_active as scaled
from scripts import check_mna_active_two_word as pair
from circuit2vult.vultgen.linear_two_word import two_word_source
from scripts import check_mna_reduction as audit
from scripts.mna_frequency_receipt import (
    require,digest,sha,finite,close_number,complex_trace,native_identity,
)
from scripts.mna_waveform_receipt import validate_peak,waveform_sha
from scripts.verify_sallen_signed_receipt import unique_object,invalid_constant,read_regular

SCOPE="experimental power-of-two equilibrated algebraic elimination; no product change"
ORDERED_SCOPE="experimental ordered two-word internal MNA state; scalar output; no new profile"


def is_binary32(value):
    return finite(value) and abs(value)<=np.finfo(np.float32).max and float(np.float32(value))==value


def verify_case(case,row,*,ordered=False):
    deck=active.reference_deck(case)
    u=np.zeros(audit.SAMPLES);u[0]=1.
    require(type(row) is dict and row.get("name")==case.name
            and row.get("netlist")==deck and row.get("netlist_sha256")==digest(deck.encode())
            and row.get("input_sha256")==waveform_sha(u)
            and type(row.get("sample_rate")) is int and row["sample_rate"]==audit.FS
            and type(row.get("samples")) is int and row["samples"]==audit.SAMPLES
            and row.get("frequency_hz")==audit.HZ.tolist()
            and row.get("reference_kind")==("finite-gain proxy" if "ideal" in case.name else "explicit finite VCVS network"),
            "Active fixture identity or stimulus differs.")
    model=active.build(case)
    targets={("node:"+n):(n,"node") for n in model.node_map if n not in ("0","GND","in")}
    targets.update({"capacitor:"+b.name:(b.name,"capacitor") for b in model.capacitor_branches})
    targets.update({"voltage_branch:"+b.name:(b.name,"voltage_branch") for b in model.voltage_branches})
    probes=row.get("probes")
    require(type(probes) is dict and probes.keys()==targets.keys(),"Active probe population differs.")
    js_flags=[];native_flags=[]
    for label,(name,kind) in targets.items():
        p=probes[label]
        current=kind=="voltage_branch"
        unit="A/V" if current else "V/V"
        diagnostics={}
        kernel=audit.reduce_independent_storage(model,name,probe=kind,equilibrate=True,diagnostics=diagnostics)
        source=two_word_source(kernel,ordered=True) if ordered else kernel.source()
        require(type(p) is dict and p.get("unit")==unit and p.get("source_sha256")==digest(source.encode())
                and sha(p.get("js_sha256")) and p.get("algebraic_equilibration")==diagnostics,
                "Active probe source, unit or equilibration differs.")
        native_identity(p.get("native_identity"))
        reference=complex_trace(p,"reference")
        js=complex_trace(p,"js")
        native=complex_trace(p,"native")
        js_cmp=audit.compare(js,reference,current=current)
        native_peak=float(np.max(abs(native-reference)))
        require(close_number(p.get("js_peak_error"),float(np.max(abs(js-reference))))
                and close_number(p.get("native_peak_error"),native_peak),"Active frequency peak differs.")
        wave=validate_peak(p.get("native_waveform_witness"),p.get("native_waveform_delta"),
                           unit=unit,samples=audit.SAMPLES,limit=float("inf"))
        floor=validate_peak(p.get("float32_floor_witness"),p.get("float32_output_floor"),
                            unit=unit,samples=audit.SAMPLES,limit=float("inf"),left_sha=wave["left_sha256"])
        require(is_binary32(wave["right"]) and is_binary32(floor["right"])
                and abs(floor["left"])<=np.finfo(np.float32).max
                and float(np.float32(floor["left"]))==floor["right"]
                and floor["peak_abs"]<=wave["peak_abs"]
                and (floor["index"]!=wave["index"] or floor["left"]==wave["left"]),"Active float32 peak or nearest witness differs.")
        limit=audit.NATIVE_WAVEFORM_A if current else audit.NATIVE_WAVEFORM_V
        require(p.get("native_waveform_limit")==limit and finite(p.get("js_terminal"))
                and is_binary32(p.get("native_terminal"))
                and (wave["index"]!=audit.SAMPLES-1 or (wave["left"]==p["js_terminal"] and wave["right"]==p["native_terminal"]))
                and (floor["index"]!=audit.SAMPLES-1 or floor["left"]==p["js_terminal"]),
                "Active tail or waveform limit differs.")
        # Each terminal/pair is only a compact witness; optional replay checks the whole trace.
        js_ok=bool(js_cmp["passed"] and abs(p["js_terminal"])<=1e-10)
        native_ok=bool(np.allclose(native,reference,atol=audit.NATIVE_CURRENT_ATOL if current else audit.NATIVE_VOLTAGE_ATOL,
                                  rtol=audit.NATIVE_RTOL) and wave["peak_abs"]<=limit and abs(p["native_terminal"])<=1e-8)
        require(p.get("js_passed") is js_ok and p.get("native_passed") is native_ok,"Active probe pass flag differs.")
        js_flags.append(js_ok);native_flags.append(native_ok)
    recomputed=active.conservation(case,probes)
    require(row.get("conservation")==recomputed,"Active conservation evidence differs.")
    js_ok=all(js_flags) and recomputed["reference"]["passed"] and recomputed["js"]["passed"]
    complete=js_ok and all(native_flags) and recomputed["native"]["passed"]
    require(("js_qualified" not in row if ordered else row.get("js_qualified") is js_ok)
            and row.get("status")==("passed" if complete else "incomplete"),
            "Active case qualification differs.")
    return js_ok,complete


def verify(report,*,remeasure=False,ordered=False):
    rows=report.get("cases") if type(report) is dict else None
    require(type(rows) is list and len(rows)==len(active.POPULATION)
            and report.get("scope")== (ORDERED_SCOPE if ordered else SCOPE) and type(report.get("population")) is int
            and report["population"]==len(rows),
            "Active fixed population or scope differs.")
    # Missing/blocked cases are deliberately unverifiable, not acceptable evidence.
    results=[verify_case(case,row,ordered=ordered) for case,row in zip(active.POPULATION,rows)]
    qualified=sum(js for js,_ in results)
    full=sum(ok for _,ok in results)
    require(("js_qualified" not in report if ordered else type(report.get("js_qualified")) is int and report["js_qualified"]==qualified)
            and report.get("status")==("passed" if full==len(rows) else "incomplete"),
            "Active summary differs.")
    if remeasure:
        require((pair.run(ordered=True) if ordered else scaled.run())==report,"Remeasured active receipt differs.")
    return {"verified":True,"status":report["status"],"population":len(rows),"js_qualified":qualified,"fully_qualified":full,
            "remeasured":remeasure}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report",type=Path)
    parser.add_argument("--remeasure",action="store_true")
    parser.add_argument("--ordered",action="store_true",help="Require the explicit ordered-pair study; no fallback")
    args=parser.parse_args()
    try:
        raw=read_regular(args.report,1024*1024)
        result=verify(json.loads(raw,object_pairs_hook=unique_object,parse_constant=invalid_constant),remeasure=args.remeasure,ordered=args.ordered)
        print(json.dumps(result,allow_nan=False))
    except (ValueError,TypeError,KeyError,OSError,OverflowError) as exc:
        parser.exit(1,f"Invalid active receipt: {exc}\n")


if __name__=="__main__":
    main()
