"""Opt-in vendor TL074 signal-branch reference for Len Popp's native buffer.

This deliberately excludes the LED indicator paths, package interaction and
unknown connector/cable parasitics. The manufacturer model nominally uses
±15 V; ±12 V is a distinct model-extrapolation diagnostic, not validation.
No manufacturer model is redistributed.
"""
import argparse
from hashlib import sha256
import itertools
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from circuit2vult.kicad import inspect_kicad_xml, parse_kicad_xml
from scripts.spice_decks import ac_responses

SOURCE_SHA="4e309f8501609a8219da2a83215dc03c802bcfd03a97712a8ae7f278aebadd9a"
MODEL_SHA="a5f384a32ed660490d7ad57b82ddad836dfcf3b462d9dd8987e8fd4de603b1f3"
LOADS=(10000,47000,100000,22000,68000,150000)
FREQS=(20,1000,20000)
PROBES=("in1","in2","o1","o2","o3","o4","o5","o6")
STATES=list(itertools.product((False,True),repeat=2))


def audit_signal_graph(xml):
    counts=inspect_kicad_xml(xml)
    if counts!={"components":32,"nets":27,"pin_contacts":124}:
        raise ValueError("Original signal source graph counts disagree.")
    root=parse_kicad_xml(xml)
    contacts={(n.get("ref"),n.get("pin")):net.get("name")
              for net in root.findall("nets/net") for n in net.findall("node")}
    values={e.get("ref"):e.findtext("value") for e in root.findall("components/comp")}
    for unit, jack, resistors, source, out_jacks in (
        ("U1","J1",("R3","R4","R5"),"IN-1",("J2","J3","J4")),
        ("U2","J5",("R8","R9","R10"),"IN-2",("J6","J7","J8")),
    ):
        if values[unit]!="TL074" or contacts[(unit,"4")]!="+12V" or contacts[(unit,"11")]!="-12V":
            raise ValueError("Amplifier type or power assignment differs.")
        if contacts[(jack,"T")]!=source:
            raise ValueError("Input tip assignment differs.")
        for index,(out,minus,plus) in enumerate(((1,2,3),(7,6,5),(8,9,10))):
            resistor=resistors[index]
            expected_out=f"OUT-{unit[-1]}-{index+1}"
            if values[resistor]!="270R" or contacts[(unit,str(plus))]!=source or (
                contacts[(unit,str(out))]!=contacts[(resistor,"1")] or
                contacts[(unit,str(minus))]!=expected_out or
                contacts[(resistor,"2")]!=expected_out or contacts[(out_jacks[index],"T")]!=expected_out
            ):
                raise ValueError("Remote-sense feedback source differs.")
    if not (contacts[("J1","TN")]=="GND" and contacts[("J5","TN")]=="IN-1" and
            values["R1"]==values["R6"]=="1M" and contacts[("R1","1")]=="IN-1" and
            contacts[("R6","1")]=="IN-2" and contacts[("R1","2")]==contacts[("R6","2")]=="GND"):
        raise ValueError("Input normalization or termination differs.")
    return counts


def verified_inputs(schematic,model):
    a,b=Path(schematic).read_bytes(),Path(model).read_bytes()
    if sha256(a).hexdigest()!=SOURCE_SHA or sha256(b).hexdigest()!=MODEL_SHA:
        raise ValueError("Require exact pinned source and manufacturer model bytes.")
    with TemporaryDirectory() as tmp:
        root=Path(tmp); (root/"original.kicad_sch").write_bytes(a)
        env=dict(os.environ)
        for key in ("XDG_CACHE_HOME","XDG_CONFIG_HOME","XDG_DATA_HOME"):
            p=root/key;p.mkdir();env[key]=str(p)
        proc=subprocess.run(["kicad-cli","sch","export","netlist","--format","kicadxml",
                             "-o","original.xml","original.kicad_sch"],cwd=root,env=env,check=True,capture_output=True,timeout=60)
        if proc.stdout.strip() or proc.stderr.strip():
            raise ValueError("CAD source export emitted messages.")
        counts=audit_signal_graph((root/"original.xml").read_bytes())
    # The exact legacy vendor archive has one DOS EOF marker at the end,
    # outside the subcircuit. Only this verified transport marker is removed.
    if not b.endswith(b"\x1a") or b.count(b"\x1a")!=1:
        raise ValueError("Expected the pinned model's terminal DOS EOF marker.")
    return counts,b[:-1].decode("ascii").replace("\r","")


def translate_linear_poly(model):
    """Explicitly translate only the two exact linear POLY statements.

    This is a separate diagnostic, not the original PSpice macro. No fitted
    components or coefficients are introduced. The original must remain
    independently qualified in an engine supporting its POLY syntax.
    """
    replacements={
        "EGND 99  0 POLY(2) (3,0) (4,0) 0 .5 .5":
            "BEGND 99 0 V=0.5*V(3,0)+0.5*V(4,0)",
        "FB    7 99 POLY(5) VB VC VE VLP VLN 0 4.715E6 -5E6 5E6 5E6 -5E6":
            "BFB 7 99 I=4.715E6*I(VB)-5E6*I(VC)+5E6*I(VE)+5E6*I(VLP)-5E6*I(VLN)",
    }
    for old,new in replacements.items():
        if model.count(old)!=1:
            raise ValueError("Exact vendor POLY statement not found once.")
        model=model.replace(old,new)
    return model


def deck(model,mask,side,rail):
    a,b=mask
    rows=[".netlist",f"VP vplus 0 {rail}",f"VN vminus 0 {-rail}",
          "RI1 in1 0 1Meg","RI2 in2 0 1Meg"]
    if a:rows.extend((f"VA sa 0 AC {int(side==0)}","RSA sa in1 1000"))
    else:rows.append("Vground in1 0 0")
    if b:rows.extend((f"VB sb 0 AC {int(side==1)}","RSB sb in2 1000"))
    else:rows.append("Vnormal in2 in1 0")
    for i,load in enumerate(LOADS,1):
        source="in1" if i<=3 else "in2"
        rows.extend((f"XU{i} {source} o{i} vplus vminus raw{i} TL074",
                     f"Rseries{i} raw{i} o{i} 270",f"Rload{i} o{i} 0 {load}"))
    return "\n".join([*rows,model.strip(),".end",""])


def measure(model):
    variants={f"{rail}-{int(a)}{int(b)}-{side}":deck(model,(a,b),side,rail)
              for rail in (12,15) for a,b in STATES for side in (0,1)}
    refs=ac_responses(variants,FREQS,probes=PROBES)
    result={}
    for rail in (12,15):
        output_error=[]; phase_error=[]; crosstalk=[]; values_seen=0
        for a,b in STATES:
            for side in (0,1):
                samples=np.asarray(refs[f"{rail}-{int(a)}{int(b)}-{side}"])
                for row in samples:
                    # Compare each output against its actual modeled noninverting input.
                    for index,source in enumerate((row[0],)*3+(row[1],)*3):
                        observed=row[index+2]
                        values_seen+=1
                        if abs(source)>1e-6:
                            gain=observed/source
                            output_error.append(abs(20*np.log10(abs(gain))))
                            phase_error.append(abs(np.angle(gain,deg=True)))
                        else:
                            crosstalk.append(abs(observed))
        result[str(rail)]={"output_AC_values":values_seen,
                           "max_abs_gain_deviation_db":max(output_error),
                           "max_abs_phase_deviation_deg":max(phase_error),
                           "max_abs_idle_output_V_per_unit_AC":max(crosstalk)}
    return {"scope":"vendor_single_channel_TL074_six_signal_feedback_paths_only",
            "source_sha256":SOURCE_SHA,"manufacturer_model_sha256":MODEL_SHA,
            "tested_loads_ohm":LOADS,"external_source_resistance_ohm":1000,
            "frequencies_hz":FREQS,"jack_masks":4,"rails_v":result,
            "excluded":["two LED feedback indicator paths","package coupling","connector/cable parasitics","physical hardware"],
            "physical_fidelity":"not_run","DSP_qualified":False}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--schematic",type=Path,required=True)
    p.add_argument("--model",type=Path,required=True)
    p.add_argument("--translate-linear-poly",action="store_true",help="Separate diagnostic, not unmodified model qualification.")
    a=p.parse_args();counts,model=verified_inputs(a.schematic,a.model)
    result=measure(translate_linear_poly(model) if a.translate_linear_poly else model);result["source_counts"]=counts
    result["variant"]="explicit_linear_POLY_translation" if a.translate_linear_poly else "unmodified_vendor_POLY"
    print(json.dumps(result,indent=2,allow_nan=False))
