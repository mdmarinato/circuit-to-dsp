"""Len Popp two 3:1 Adder: actual source-bound translated macro diagnostics.

The two TI models are single-channel PSpice macros; the original POLY
execution is retained as unqualified. Indicator loops, power/connector
parasitics, package interaction and physical measurement are absent.
"""
import argparse
from hashlib import sha256
import itertools
import json
import math
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from circuit2dsp.native_bundle import read_native_bundle
from circuit2dsp.native_hierarchy_source import verify_hierarchy_dependencies
from circuit2vult.kicad_hierarchy import inspect_hierarchy_with_coverage
from circuit2vult.kicad import parse_kicad_xml
from scripts.check_len_buff_mult_tl074 import translate_linear_poly,MODEL_SHA as TL074_SHA
from scripts.spice_decks import ac_responses

INVENTORY={"Adder.kicad_sch":"70f3d1078f667aeaa9fe07c7d629a9a103c2cfdb4c0bb86e3b0812742e70cb17",
           "PanelPower.kicad_sch":"91124b6e98711c313d6131774a38d78cef0703050fc877348cf64788a15e5569"}
TL072_SHA="74e89d558163615ac7a19f0c783101a6f8af77fb6d80bd3c20c6ab66426561cd"
LOADS=(47000,100000)
FREQS=(20,125,1000,5000,10000,20000,40000)
MASKS=((True,)*6,(False,)*6,(True,False,False,False,False,False),
       (False,True,False,False,True,False),(False,False,True,False,False,True),
       (False,False,False,True,False,False),(True,True,False,True,False,True),
       (False,True,True,False,True,True))
PROBES=("out1","out2")


def audit_signal(xml):
    topology,c=inspect_hierarchy_with_coverage(xml)
    if (c["sheet_count"],c["components"],c["net_count"],c["observed_contact_count"])!=(2,52,31,176) or not c["all_declared_contacts_represented"]:
        raise ValueError("Original hierarchy or declared pin coverage differs.")
    root=parse_kicad_xml(xml)
    values={p.get("ref"):p.findtext("value") for p in root.findall("components/comp")}
    partnum={p.get("ref"):next((x.text for x in p.findall("fields/field") if x.get("name")=="ManufacturerPartNum"),None)
             for p in root.findall("components/comp")}
    net={(n.get("ref"),n.get("pin")):g.get("name") for g in root.findall("nets/net") for n in g.findall("node")}
    # Verify every signal branch and the exact raw/post-resistor feedback topology.
    for channel,quad,buf_units,jacks,bias,sums,fb,ri,ro,series,cap,aout,inv in (
        (1,"U1",((12,13,14),(3,2,1),(5,6,7)),(1,2,3),("R1","R2","R3"),("R4","R5","R6"),"R7","R8","R9","R10","C1","1","2"),
        (2,"U4",((5,6,7),(3,2,1),(12,13,14)),(5,6,7),("R11","R12","R13"),("R14","R15","R16"),"R17","R18","R19","R20","C2","7","6")):
        def get(ref,pin):return net[(ref,str(pin))]
        for i,(plus,minus,out) in enumerate(buf_units):
            in_net=f"IN-{channel}-{i+1}"; j=f"J{jacks[i]}"
            if not (get(j,"T")==in_net and get(j,"TN")==get(j,"S")=="GND"
                    and values[bias[i]]=="1M" and get(bias[i],1)==in_net and get(bias[i],2)=="GND"
                    and get(quad,plus)==in_net and get(quad,minus)==get(quad,out)==get(sums[i],1)
                    and values[sums[i]]=="10K" and get(sums[i],2)==get(quad,9)==get(fb,1)):
                raise ValueError(f"Source input or unity buffer connection differs: channel {channel} input {i+1}")
        outnet=f"OUT-{channel}"
        if not (values[fb]==values[ri]==values[ro]=="10K" and values[series]=="270R" and values[cap]=="5P6"
                and get(quad,10)=="GND" and get(quad,8)==get(fb,2)==get(ri,1)
                and get(ri,2)==get(ro,1)==get(cap,1)==get("U2",inv)
                and get("U2",aout)==get(cap,2)==get(series,1)
                and get(ro,2)==get(series,2)==get("J4" if channel==1 else "J8","T")==outnet
                and get("U2",3 if channel==1 else 5)=="GND"):
            raise ValueError(f"Source summing, sense pickup or compensation differs: channel {channel}")
    if any(partnum[u]!="TL074BCN" for u in ("U1","U4")) or partnum["U2"]!="TL072BCP":
        raise ValueError("Native signal amplifier manufacturer identity differs.")
    return c


def checked_source(directory):
    sources=read_native_bundle(directory,INVENTORY)
    dependencies=verify_hierarchy_dependencies(sources,"Adder.kicad_sch")
    with TemporaryDirectory() as tmp:
        root=Path(tmp)
        for name,data in sources.items():(root/name).write_bytes(data)
        env=dict(os.environ)
        for key in ("XDG_CACHE_HOME","XDG_CONFIG_HOME","XDG_DATA_HOME"):
            p=root/key;p.mkdir();env[key]=str(p)
        r=subprocess.run(["kicad-cli","sch","export","netlist","--format","kicadxml","-o","export.xml","Adder.kicad_sch"],
                         cwd=root,env=env,capture_output=True,check=True,timeout=60)
        if r.stdout.strip() or r.stderr.strip():raise ValueError("CAD export emitted messages.")
        source=audit_signal((root/"export.xml").read_bytes())
    if source["sheet_count"]!=dependencies["declared_sheet_instances"]:raise ValueError("Sheet count mismatch.")
    return source


def model_bytes(path,expected):
    b=Path(path).read_bytes()
    if sha256(b).hexdigest()!=expected or not b.endswith(b"\x1a") or b.count(b"\x1a")!=1:
        raise ValueError("Require exact vendor model and DOS EOF marker.")
    return b[:-1].decode("ascii").replace("\r","")


def deck(m74,m72,mask,driver,rail,*,ideal=False,cap_omitted=False,source_ohm=1000,loads=LOADS):
    if (type(source_ohm) not in (int,float) or not math.isfinite(source_ohm) or source_ohm<=0
            or not isinstance(loads,(tuple,list)) or len(loads)!=2
            or any(type(v) not in (int,float) or not math.isfinite(v) or v<=0 for v in loads)):
        raise ValueError("Require explicit finite positive external source and loads.")
    rows=[".netlist",f"VP vplus 0 {rail}",f"VN vminus 0 {-rail}"]
    for i,plugged in enumerate(mask,1):
        rows.append(f"RB{i} in{i} 0 1Meg")
        if plugged:rows.extend((f"VS{i} s{i} 0 AC {int(i==driver)}",f"RS{i} s{i} in{i} {source_ohm}"))
        else:rows.append(f"VNORM{i} in{i} 0 0")
        rows.append(f"EBUF{i} buf{i} 0 in{i} buf{i} 1e8" if ideal else f"XBUF{i} in{i} buf{i} vplus vminus buf{i} TL074")
    for chan in (1,2):
        for i in range(3*chan-2,3*chan+1):rows.append(f"RSUM{i} buf{i} sum{chan} 10k")
        rows.extend((f"RFB{chan} neg{chan} sum{chan} 10k",
                     f"ESUM{chan} neg{chan} 0 0 sum{chan} 1e8" if ideal else f"XSUM{chan} 0 sum{chan} vplus vminus neg{chan} TL074",
                     f"RIN{chan} neg{chan} inv{chan} 10k",f"RF{chan} out{chan} inv{chan} 10k",
                     f"EOUT{chan} raw{chan} 0 0 inv{chan} 1e8" if ideal else f"XOUT{chan} 0 inv{chan} vplus vminus raw{chan} TL072",
                     f"RISO{chan} raw{chan} out{chan} 270",f"RL{chan} out{chan} 0 {loads[chan-1]}"))
        if not cap_omitted:rows.append(f"CCOMP{chan} raw{chan} inv{chan} 5.6p")
    if not ideal:rows.extend((m74.strip(),m72.strip()))
    return "\n".join([*rows,".end",""])


def measure(m74,m72):
    variants={}; cases=[]
    for rail,mask,driver in itertools.product((12,15),MASKS,range(1,7)):
        key=f"{rail}-{''.join(str(int(b)) for b in mask)}-{driver}"
        variants[key+"-ideal"]=deck(m74,m72,mask,driver,rail,ideal=True)
        variants[key+"-translated"]=deck(m74,m72,mask,driver,rail)
        cases.append((key,rail,mask,driver))
    refs=ac_responses(variants,FREQS,probes=PROBES)
    active=[];idle=[]
    for key,rail,mask,driver in cases:
        a=np.asarray(refs[key+"-ideal"]); b=np.asarray(refs[key+"-translated"])
        for i in range(2):
            if mask[driver-1] and (driver-1)//3==i:
                error=b[:,i]/a[:,i]
                active.append({"rail":rail,"mask":list(mask),"driver":driver,"output":i+1,
                               "max_gain_error_db":float(np.max(abs(20*np.log10(abs(error))))),
                               "max_phase_error_deg":float(np.max(abs(np.angle(error,deg=True))))})
            else:idle.append(float(np.max(abs(b[:,i]))))
    return {"scope":"Len_Adder_translated_vendor_vs_independent_ideal_signal_only",
            "frequency_hz":FREQS,"tested_masks":len(MASKS),"output_AC_observations_per_variant":len(cases)*len(FREQS)*2,
            "nominal_rails_v":[12,15],"loads_ohm":LOADS,"external_source_resistors_ohm":1000,
            "active_basis_cases":len(active),"idle_basis_cases":len(idle),
            "max_gain_error_db":max(x["max_gain_error_db"] for x in active),
            "max_phase_error_deg":max(x["max_phase_error_deg"] for x in active),"max_idle_voltage":max(idle),
            "active":active,"TL072_original_qualified":False,"TL074_original_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--directory",type=Path,required=True);p.add_argument("--tl074",type=Path,required=True)
    p.add_argument("--tl072",type=Path,required=True)
    a=p.parse_args();c=checked_source(a.directory)
    m74=translate_linear_poly(model_bytes(a.tl074,TL074_SHA));m72=translate_linear_poly(model_bytes(a.tl072,TL072_SHA))
    r=measure(m74,m72);r["source_counts"]=c
    print(json.dumps(r,indent=2,allow_nan=False))
