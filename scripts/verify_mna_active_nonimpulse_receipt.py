"""Verify compact ordered active nonimpulse reports; optionally replay all traces."""
import argparse
import json
from pathlib import Path

import numpy as np

from circuit2vult.vultgen.linear_two_word import two_word_source
from scripts import check_mna_active_conservation as active
from scripts import check_mna_active_nonimpulse as study
from scripts import check_mna_reduction as audit
from scripts.check_mna_native_render import series_nonimpulse_stimulus
from scripts.mna_frequency_receipt import require,digest,sha,finite,close_number,native_identity
from scripts.mna_waveform_receipt import validate_peak,waveform_sha
from scripts.verify_mna_active_receipt import is_binary32
from scripts.verify_sallen_signed_receipt import unique_object,invalid_constant,read_regular

SCOPE="fixed active nonimpulse, unreduced trapezoidal MNA reference; no product scope"


def verify_ratio(row,absolute,reference,*,unit,atol,rtol):
    require(type(row) is dict and row.keys()=={"unit","samples","index","actual","reference","peak_ratio",
                                              "actual_sha256","reference_sha256"}
            and row["unit"]==unit and type(row["samples"]) is int and row["samples"]==len(reference)
            and type(row["index"]) is int and 0<=row["index"]<len(reference)
            and finite(row["actual"]) and finite(row["reference"])
            and row["reference"]==reference[row["index"]]
            and row["actual_sha256"]==absolute["left_sha256"]
            and row["reference_sha256"]==absolute["right_sha256"],
            "Nonimpulse ratio witness identity differs.")
    expected=abs(row["actual"]-row["reference"])/(atol+rtol*abs(row["reference"]))
    at_absolute=absolute["peak_abs"]/(atol+rtol*abs(absolute["right"]))
    require(close_number(row["peak_ratio"],expected)
            and (row["peak_ratio"]>=at_absolute or close_number(row["peak_ratio"],at_absolute))
            and (abs(row["actual"]-row["reference"])<=absolute["peak_abs"]
                 or close_number(abs(row["actual"]-row["reference"]),absolute["peak_abs"]))
            and (row["index"]!=absolute["index"] or row["actual"]==absolute["left"]),
            "Nonimpulse maximum ratio arithmetic differs.")
    return row["peak_ratio"]<=1. and abs(row["actual"]-row["reference"])<=atol+rtol*abs(row["reference"])


def verify_case(case,row):
    u=series_nonimpulse_stimulus()
    model=active.build(case)
    full,diagnostics=study.full_reference(model,u)
    require(type(row) is dict and row.get("name")==case.name
            and row.get("input_sha256")==waveform_sha(u)
            and row.get("netlist_sha256")==digest(active.reference_deck(case).encode())
            and type(row.get("samples")) is int and row["samples"]==len(u)
            and type(row.get("rate")) is int and row["rate"]==audit.FS
            and row.get("reference_diagnostics")==diagnostics,
            "Nonimpulse fixture, input or unreduced reference differs.")
    def node(index):
        return full[:,index-1] if index else np.zeros(len(u))
    targets={"node:"+name:(name,"node",node(index)) for name,index in model.node_map.items() if name not in ("0","GND","in")}
    targets.update({"capacitor:"+b.name:(b.name,"capacitor",node(b.positive)-node(b.negative)) for b in model.capacitor_branches})
    targets.update({"voltage_branch:"+b.name:(b.name,"voltage_branch",full[:,b.row]) for b in model.voltage_branches})
    probes=row.get("probes")
    require(type(probes) is dict and probes.keys()==targets.keys(),"Nonimpulse probe population differs.")
    flags=[]
    for label,(name,kind,ref) in targets.items():
        p=probes[label]
        current=kind=="voltage_branch"
        unit="A/V" if current else "V/V"
        atol=audit.CURRENT_ATOL if current else audit.ATOL
        limit=audit.NATIVE_WAVEFORM_A if current else audit.NATIVE_WAVEFORM_V
        kernel=audit.reduce_independent_storage(model,name,probe=kind,equilibrate=True)
        require(type(p) is dict and p.get("unit")==unit and p.get("source_sha256")==digest(two_word_source(kernel,ordered=True).encode())
                and p.get("ordinary_source_sha256")==digest(kernel.source().encode())
                and sha(p.get("ordinary_js_sha256")) and sha(p.get("ordered_js_sha256"))
                and p.get("native_limit")==limit,"Nonimpulse source, unit or limits differ.")
        native_identity(p.get("native_identity"))
        ratios=[]
        absolute=[]
        for name in ("ordinary","ordered"):
            witness=p.get(name+"_reference")
            peak=validate_peak(witness,witness.get("peak_abs") if type(witness) is dict else None,
                               unit=unit,samples=len(u),limit=float("inf"),right_sha=waveform_sha(ref))
            require(peak["right"]==ref[peak["index"]],"Nonimpulse reference sample differs.")
            ratios.append(verify_ratio(p.get(name+"_reference_ratio"),peak,ref,unit=unit,atol=atol,rtol=audit.RTOL))
            absolute.append(peak)
        wave=p.get("native_waveform")
        wave=validate_peak(wave,wave.get("peak_abs") if type(wave) is dict else None,unit=unit,samples=len(u),
                           limit=float("inf"),left_sha=absolute[1]["left_sha256"])
        floor=p.get("float32_floor")
        floor=validate_peak(floor,floor.get("peak_abs") if type(floor) is dict else None,unit=unit,samples=len(u),
                            limit=float("inf"),left_sha=absolute[1]["left_sha256"])
        require(is_binary32(wave["right"]) and is_binary32(floor["right"])
                and abs(floor["left"])<=np.finfo(np.float32).max and float(np.float32(floor["left"]))==floor["right"]
                and floor["peak_abs"]<=wave["peak_abs"]
                and (floor["index"]!=wave["index"] or floor["left"]==wave["left"]),
                "Nonimpulse nearest float32 witness differs.")
        require(finite(p.get("ordinary_terminal")) and finite(p.get("ordered_terminal")) and is_binary32(p.get("native_terminal")),
                "Nonimpulse terminal samples differ.")
        for name,peak in zip(("ordinary","ordered"),absolute):
            ratio=p[name+"_reference_ratio"]
            require((peak["index"]!=len(u)-1 or peak["left"]==p[name+"_terminal"])
                    and (ratio["index"]!=len(u)-1 or ratio["actual"]==p[name+"_terminal"]),
                    "Nonimpulse reference terminal witness differs.")
        require((wave["index"]!=len(u)-1 or (wave["left"]==p["ordered_terminal"] and wave["right"]==p["native_terminal"]))
                and (floor["index"]!=len(u)-1 or floor["left"]==p["ordered_terminal"]),"Nonimpulse native terminal witness differs.")
        # When compact witnesses overlap, the same trace hash/index must
        # bind the same actual value in every relation.
        seen={}
        def bind(trace,index,value):
            key=(trace,index)
            require(key not in seen or seen[key]==value,"Overlapping nonimpulse trace samples differ.")
            seen[key]=value
        for peak in (*absolute,wave,floor):
            bind(peak["left_sha256"],peak["index"],peak["left"])
            bind(peak["right_sha256"],peak["index"],peak["right"])
        for name,peak in zip(("ordinary","ordered"),absolute):
            ratio=p[name+"_reference_ratio"]
            bind(ratio["actual_sha256"],ratio["index"],ratio["actual"])
            bind(ratio["reference_sha256"],ratio["index"],ratio["reference"])
            bind(peak["left_sha256"],len(u)-1,p[name+"_terminal"])
        bind(wave["right_sha256"],len(u)-1,p["native_terminal"])
        expected=(ratios[0] and abs(p["ordinary_terminal"])<=1e-10,
                  ratios[1] and abs(p["ordered_terminal"])<=1e-10,
                  wave["peak_abs"]<=limit and abs(p["native_terminal"])<=1e-8)
        require(all(p.get(key) is flag for key,flag in zip(("ordinary_passed","js_passed","native_passed"),expected)),
                "Nonimpulse pass flag differs.")
        flags.append(expected)
    complete=all(all(f) for f in flags)
    require(row.get("status")==("passed" if complete else "incomplete"),"Nonimpulse case status differs.")
    return flags,complete


def verify(report,*,remeasure=False):
    rows=report.get("cases") if type(report) is dict else None
    require(type(rows) is list and len(rows)==len(active.POPULATION)
            and report.get("scope")==SCOPE and type(report.get("population")) is int
            and report["population"]==len(rows),"Nonimpulse fixed population or scope differs.")
    results=[verify_case(case,row) for case,row in zip(active.POPULATION,rows)]
    flags=[f for probes,_ in results for f in probes]
    complete=sum(ok for _,ok in results)
    expected="passed" if complete==len(rows) else "incomplete"
    require(report.get("status")==expected,"Nonimpulse summary differs.")
    if remeasure:
        require(study.run()==report,"Remeasured nonimpulse receipt differs.")
    return {"verified":True,"status":expected,"population":len(rows),"probes":len(flags),
            "ordinary_qualified":sum(f[0] for f in flags),"js_qualified":sum(f[1] for f in flags),
            "native_qualified":sum(f[2] for f in flags),"fully_qualified":complete,"remeasured":remeasure}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report",type=Path)
    parser.add_argument("--remeasure",action="store_true")
    args=parser.parse_args()
    try:
        report=json.loads(read_regular(args.report,1024*1024),object_pairs_hook=unique_object,parse_constant=invalid_constant)
        print(json.dumps(verify(report,remeasure=args.remeasure),allow_nan=False))
    except (ValueError,TypeError,KeyError,OSError,OverflowError) as exc:
        parser.exit(1,f"Invalid nonimpulse receipt: {exc}\n")


if __name__=="__main__":
    main()
