"""Exact source contact ledger and dual Attenuverter normal/pot contract.

No replacement values or assumed jack insertion behavior, only pin and net
identity from the pinned CAD export and author's documented normal contacts.
The LM4040 reference behavior and active stages are not modeled here.
"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as MutableET
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from circuit2vult.kicad import parse_kicad_xml
from circuit2vult.kicad_hierarchy import inspect_hierarchy_with_coverage
from scripts.check_len_attenuverter_intake import pinned


def review(xml):
    _,coverage=inspect_hierarchy_with_coverage(xml)
    if (coverage["components"],coverage["net_count"],coverage["observed_contact_count"])!=(47,32,160):
        raise ValueError("Pinned source population differs.")
    root=parse_kicad_xml(xml)
    components={v.get("ref"):v for v in root.findall("components/comp")}
    contacts={ref:{} for ref in components}
    for net in root.findall("nets/net"):
        for p in net.findall("node"):contacts[p.get("ref")][p.get("pin")]=net.get("name")
    expected={
      "J1":{"T":"IN-1","TN":"+5VREF","S":"GND"},
      "J2":{"T":"OUT-1","TN":"OUT-1-NORMAL","S":"GND"},
      "J3":{"T":"IN-2","TN":"IN-1","S":"GND"},
      "J4":{"T":"OUT-2","TN":"unconnected-(J4-PadTN)","S":"GND"},
      "RV1":{"1":"GAIN-POT-1","2":"GAIN-1","3":"GND"},
      "RV2":{"1":"+5VREF","2":"OFFSET-1","3":"-5VREF"},
      "RV3":{"1":"GAIN-POT-2","2":"GAIN-2","3":"GND"},
      "RV4":{"1":"+5VREF","2":"OFFSET-2","3":"-5VREF"},
      "U3":{"1":"+5VREF","2":"GND"},
      "U4":{"1":"GND","2":"-5VREF"},
      "R13":{"1":"OUT-1-NORMAL","2":"Net-(U2D--)"},
    }
    if any(contacts[ref]!=v for ref,v in expected.items()):
        raise ValueError("Original pot, normalled jack, reference or cross-channel contact differs.")
    if any(components[f"RV{i}"].findtext("value")!="100K" for i in range(1,5)):
        raise ValueError("Original pot resistance differs.")
    if any(components[f"U{i}"].findtext("value")!="LM4040" for i in (3,4)):
        raise ValueError("Original reference component identity differs.")
    for a,b in (("J5","J6"),("J7","J8")):
        if contacts[a]!=contacts[b] or set(contacts[a])!={str(i) for i in range(1,10)}:
            raise ValueError("Original connector mating differs.")
    ledger=[]
    for ref,v in components.items():
        part=next((f.text for f in v.findall("fields/field") if f.get("name")=="ManufacturerPartNum"),None)
        ledger.append({"ref":ref,"value":v.findtext("value"),"manufacturer_part":part,"contacts":contacts[ref]})
    return {"scope":"original_dual_attenuverter_complete_declared_contact_ledger_only","coverage":coverage,
            "ledger":ledger,"reviewed_normal_pot_reference_contacts":expected,"mating_pin_pairs":18,
            "potentiometer_total_ohm":100000,"reference_behavior_qualified":False,"jack_dynamics_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


def negative_controls(xml):
    results=[]
    for label,ref,pin,dest in (("input_normal","J3","TN","GND"),
                               ("offset_wiper","RV2","2","+5VREF"),
                               ("mating_pair","J6","1","GND")):
        root=MutableET.fromstring(xml);nets=root.findall("nets/net")
        to,=[n for n in nets if n.get("name")==dest]
        (old,node),=[(n,p) for n in nets for p in n.findall("node") if (p.get("ref"),p.get("pin"))==(ref,pin)]
        if old is to:raise ValueError("Control did not change a contact.")
        old.remove(node);to.append(node)
        try:review(MutableET.tostring(root))
        except ValueError as e:
            results.append({"control":label,"refused":True,"reason":str(e)})
        else:raise ValueError("Mutated contact unexpectedly accepted.")
    return results


def measure(directory):
    files=pinned(directory)
    with TemporaryDirectory() as tmp:
        p=Path(tmp)
        for name,b in files.items():
            if name.endswith(".kicad_sch"):(p/name).write_bytes(b)
        env=dict(os.environ)
        for k in ("XDG_CACHE_HOME","XDG_CONFIG_HOME","XDG_DATA_HOME"):
            q=p/k;q.mkdir();env[k]=str(q)
        run=subprocess.run(["kicad-cli","sch","export","netlist","--format","kicadxml","-o","fresh.xml","Attenuverter.kicad_sch"],
                           cwd=p,env=env,capture_output=True,check=True,timeout=60)
        if run.stdout.strip() or run.stderr.strip():raise ValueError("CAD export emitted messages.")
        xml=(p/"fresh.xml").read_bytes()
        result=review(xml);result["negative_controls"]=negative_controls(xml)
        return result


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),indent=2,allow_nan=False))
