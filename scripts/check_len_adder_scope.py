"""Account for every source component/contact without claiming model equivalence.

The manufacturer LED document is a pinned data sheet, not a SPICE model.
All declared contacts remain in the ledger, including intentionally unconnected
jack normal contacts. A1 is explicitly pinless in the original CAD source.
"""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as MutableET
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from circuit2dsp.native_bundle import read_native_bundle
from circuit2dsp.native_hierarchy_source import verify_hierarchy_dependencies
from circuit2vult.kicad import parse_kicad_xml
from scripts.check_len_adder_signal_reference import INVENTORY,audit_signal

LED_SHA="e76a674b2a250e80b18253ae57cb58bedd2bc67cdc4d8ad1202a2c9678a67c90"
LED_URL="https://www.kingbrightusa.com/images/catalog/spec/wp937gyw.pdf"
GROUPS={
    "signal_partial": ("C1","C2",*(f"R{i}" for i in range(1,21)),"U1","U2","U4",*(f"J{i}" for i in range(1,9))),
    "indicator_unmodeled": ("D1","D2","R21","R22","U3"),
    "power_and_cable_unmodeled": ("A1",*(f"C{i}" for i in range(3,13)),"J9"),
    "mating_connectors_logical_only": ("J10","J11"),
}


def extract(xml):
    coverage=audit_signal(xml)
    root=parse_kicad_xml(xml)
    groups={ref:scope for scope,refs in GROUPS.items() for ref in refs}
    comps={p.get("ref"):p for p in root.findall("components/comp")}
    if set(comps)!=set(groups) or sum(map(len,GROUPS.values()))!=len(comps):
        raise ValueError("Not every source component belongs to exactly one reviewed group.")
    contacts={ref:{} for ref in comps}
    for n in root.findall("nets/net"):
        for p in n.findall("node"):
            ref,pin=p.get("ref"),p.get("pin")
            if pin in contacts[ref]:raise ValueError("Duplicate source contact.")
            contacts[ref][pin]=n.get("name")
    if sum(map(len,contacts.values()))!=176 or [ref for ref,v in contacts.items() if not v]!=["A1"]:
        raise ValueError("Source contact/pinless ledger differs.")
    for n,jack,inp,out,inv,res in ((1,"J4","3","1","2","R21"),(2,"J8","5","7","6","R22")):
        c=contacts
        if (c[jack]["T"]!=c["U3"][inp] or c[jack]["TN"]!=f"unconnected-({jack}-PadTN)"
                or c[f"D{n}"]["2"]!=c["U3"][out]
                or not (c[f"D{n}"]["1"]==c["U3"][inv]==c[res]["1"])):
            raise ValueError("Indicator signal pickup or topology differs.")
        if c[f"D{n}"]["1"]!=c[res]["1"] or c[res]["2"]!="GND" or comps[res].findtext("value")!="1K":
            raise ValueError("Indicator feedback/load differs.")
    if contacts["J10"]!=contacts["J11"] or set(contacts["J10"])!={str(i) for i in range(1,14)}:
        raise ValueError("Mating connectors differ.")
    power=contacts["J9"]
    if any(power[str(i)]!=("-12V" if i in (1,2) else "+12V" if i in (9,10) else "GND") for i in range(1,11)):
        raise ValueError("Power header differs.")
    for ref,part in (("D1","WP937GYW"),("D2","WP937GYW"),("U3","TL072BCP")):
        observed=next((v.text for v in comps[ref].findall("fields/field") if v.get("name")=="ManufacturerPartNum"),None)
        if observed!=part:raise ValueError("Indicator manufacturer identity differs.")
    ledger=[{"ref":ref,"value":p.findtext("value"),"scope":groups[ref],"contacts":contacts[ref]}
            for ref,p in comps.items()]
    return {"scope":"source_revision_component_and_contact_ledger_only","counts":coverage,
            "component_groups":{k:len(v) for k,v in GROUPS.items()},"ledger":ledger,
            "mating_pin_pairs":13,"unconnected_output_jack_contacts":["J4.TN","J8.TN"],
            "pinless_original_components":["A1"],"complete_declared_component_ledger":True,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


def negative_controls(xml):
    """Mutate explicit ledger contacts on copies; never modify source files."""
    cases=(("indicator_feedback","D1","1","LED-1-1","Indicator signal pickup or topology differs."),
           ("connector_mating","J11","1","IN-1-2","Mating connectors differ."),
           ("power_header","J9","10","GND","Power header differs."))
    results=[]
    for label,ref,pin,target,expected in cases:
        root=MutableET.fromstring(xml)
        nets=root.findall("nets/net")
        dst,=[n for n in nets if n.get("name")==target]
        (old,node),=[(n,p) for n in nets for p in n.findall("node") if (p.get("ref"),p.get("pin"))==(ref,pin)]
        if old is dst:raise ValueError("Negative control has no effect.")
        old.remove(node);dst.append(node)
        try:extract(MutableET.tostring(root))
        except ValueError as e:
            if str(e)!=expected:raise ValueError("Unexpected negative-control refusal.") from e
            results.append({"control":label,"refused":True,"reason":str(e)})
        else:raise ValueError("Negative control unexpectedly accepted.")
    return results


def datasheet(path):
    b=Path(path).read_bytes()
    if sha256(b).hexdigest()!=LED_SHA:raise ValueError("Require exact reviewed Kingbright document.")
    data=subprocess.check_output(["pdftotext","-layout",str(path),"-"],text=True,timeout=30)
    for term in ("WP937GYW","V.11B","06/15/2019","2.2","2.1","2.5","Capacitance"):
        if term not in data:raise ValueError("Reviewed PDF facts unavailable.")
    return {"part":"WP937GYW","manufacturer":"Kingbright","revision":"V.11B","date":"2019-06-15",
            "url":LED_URL,"sha256":LED_SHA,"observed_typical_forward_v_at_20mA_25C":{"green":2.2,"yellow":2.1},
            "observed_max_forward_v_at_20mA_25C":{"green":2.5,"yellow":2.5},
            "observed_typical_capacitance_pF":{"green":15,"yellow":20},
            "manufacturer_SPICE_model_available_in_reviewed_document":False,"LED_behavior_qualified":False}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--led-datasheet",type=Path,required=True);a=p.parse_args()
    source=read_native_bundle(a.directory,INVENTORY);verify_hierarchy_dependencies(source,"Adder.kicad_sch")
    with TemporaryDirectory() as tmp:
        r=Path(tmp)
        for name,b in source.items():(r/name).write_bytes(b)
        env=dict(os.environ)
        for key in ("XDG_CACHE_HOME","XDG_CONFIG_HOME","XDG_DATA_HOME"):
            q=r/key;q.mkdir();env[key]=str(q)
        cmd=subprocess.run(["kicad-cli","sch","export","netlist","--format","kicadxml","-o","fresh.xml","Adder.kicad_sch"],
                           cwd=r,env=env,check=True,capture_output=True,timeout=60)
        if cmd.stdout.strip() or cmd.stderr.strip():raise ValueError("CAD export emitted messages.")
        xml=(r/"fresh.xml").read_bytes()
        result=extract(xml)
        result["negative_controls"]=negative_controls(xml)
    result["led_datasheet"]=datasheet(a.led_datasheet)
    print(json.dumps(result,indent=2,allow_nan=False))
