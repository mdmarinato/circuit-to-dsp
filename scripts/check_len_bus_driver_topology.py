"""Pinned Bus Driver complete literal contact ledger and mutation controls.

An ideal follower is not the original electrical model. Review four separate
feedback paths after each 270 ohm resistor, the jack and DPDT contacts, bus
power and mating interfaces. Keep literal no-connects and pinless A1.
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
from scripts.check_len_mixer1_intake import review_xml
from scripts.check_len_bus_driver_intake import pinned

# Exact reviewed source contacts, not values inferred from the board or README.
EXPECTED={
 "A1":("Cable_Eurorack_16",{}),
 "C1":("10U",{"1":"+12V","2":"GND"}),
 "C2":("10U",{"1":"GND","2":"-12V"}),
 "C3":("100N",{"1":"+12V","2":"GND"}),
 "C4":("100N",{"1":"GND","2":"-12V"}),
 "D1":("MBR150",{"1":"+12V","2":"Net-(D1-A)"}),
 "D2":("MBR150",{"1":"Net-(D2-K)","2":"-12V"}),
 "J1":("WQP-PJ398",{"S":"GND","T":"IN-CV","TN":"GND"}),
 "J2":("WQP-PJ398",{"S":"GND","T":"OUT-CV-FRONT","TN":"unconnected-(J2-PadTN)"}),
 "J3":("WQP-PJ398",{"S":"GND","T":"IN-GATE","TN":"GND"}),
 "J4":("WQP-PJ398",{"S":"GND","T":"OUT-GATE-FRONT","TN":"unconnected-(J4-PadTN)"}),
 "J5":("Conn_01x08",{"1":"Net-(D2-K)","2":"GND","3":"GND","4":"GND","5":"Net-(D1-A)",
                       "6":"unconnected-(J5-+5V-Pad6)","7":"BUS-CV","8":"BUS-GATE"}),
 "J6":("Conn_Front",{"1":"GND","2":"IN-CV","3":"OUT-CV-FRONT","4":"OUT-CV-BUS","5":"BUS-CV"}),
 "J7":("Conn_Front",{"1":"IN-GATE","2":"OUT-GATE-FRONT","3":"OUT-GATE-BUS","4":"BUS-GATE","5":"GND"}),
 "J8":("Conn_Back",{"1":"GND","2":"IN-CV","3":"OUT-CV-FRONT","4":"OUT-CV-BUS","5":"BUS-CV"}),
 "J9":("Conn_Back",{"1":"IN-GATE","2":"OUT-GATE-FRONT","3":"OUT-GATE-BUS","4":"BUS-GATE","5":"GND"}),
 "R1":("1M",{"1":"IN-CV","2":"GND"}),
 "R2":("1M",{"1":"IN-GATE","2":"GND"}),
 "R3":("270R",{"1":"Net-(R3-Pad1)","2":"OUT-CV-FRONT"}),
 "R4":("270R",{"1":"Net-(R4-Pad1)","2":"OUT-CV-BUS"}),
 "R5":("270R",{"1":"Net-(R5-Pad1)","2":"OUT-GATE-FRONT"}),
 "R6":("270R",{"1":"Net-(R6-Pad1)","2":"OUT-GATE-BUS"}),
 "SW1":("SW_DPDT",{"1":"OUT-CV-BUS","2":"BUS-CV","3":"unconnected-(SW1-C-Pad3)",
                   "4":"OUT-GATE-BUS","5":"BUS-GATE","6":"unconnected-(SW1-C-Pad6)"}),
 "U1":("TL074",{"1":"Net-(R6-Pad1)","2":"OUT-GATE-BUS","3":"IN-GATE","4":"+12V",
                 "5":"IN-GATE","6":"OUT-GATE-FRONT","7":"Net-(R5-Pad1)","8":"Net-(R3-Pad1)",
                 "9":"OUT-CV-FRONT","10":"IN-CV","11":"-12V","12":"IN-CV","13":"OUT-CV-BUS","14":"Net-(R4-Pad1)"})
}

FOLLOWERS=(("cv_front","R3","10","9","8"),("cv_bus","R4","12","13","14"),
           ("gate_front","R5","5","6","7"),("gate_bus","R6","3","2","1"))


def review(xml):
    coverage=review_xml(xml)
    if (coverage["components"],coverage["nets"],coverage["contacts"],coverage["declared_unit_contacts"])!=(24,22,84,84):
        raise ValueError("Original source population differs.")
    if coverage["declared_missing_from_xml"] or coverage["observed_without_unit_declaration"] or coverage["explicitly_excluded_refs"]!=["A1"]:
        raise ValueError("Incomplete or changed source contact coverage.")
    root=parse_kicad_xml(xml)
    parts={v.get("ref"):v for v in root.findall("components/comp")}
    contacts={ref:{} for ref in parts}
    for net in root.findall("nets/net"):
        for p in net.findall("node"):contacts[p.get("ref")][p.get("pin")]=net.get("name")
    if set(parts)!=set(EXPECTED):raise ValueError("Original source component references differ.")
    ledger=[]
    for ref,part in parts.items():
        value=part.findtext("value")
        if (value,contacts[ref])!=EXPECTED[ref]:raise ValueError("Original component or contact differs: "+ref)
        model=next((f.text for f in part.findall("fields/field") if f.get("name")=="ManufacturerPartNum"),None)
        ledger.append({"ref":ref,"value":value,"manufacturer_part":model,"contacts":contacts[ref]})
    paths=[]
    for name,res,positive,negative,output in FOLLOWERS:
        r=contacts[res];u=contacts["U1"]
        if r["1"]!=u[output] or r["2"]!=u[negative]:raise ValueError("Feedback is not post-resistor.")
        paths.append({"path":name,"resistor":res,"resistance_ohm":270,"positive_pin":positive,
                      "negative_pin":negative,"output_pin":output,"feedback_net":u[negative]})
    for a,b in (("J6","J8"),("J7","J9")):
        if contacts[a]!=contacts[b]:raise ValueError("Mating pin identities differ.")
    return {"scope":"pinned_bus_driver_complete_declared_contact_ledger_only","coverage":coverage,
            "ledger":ledger,"post_resistor_feedback":paths,"mating_pin_pairs":10,
            "grounded_input_normals":["J1","J3"],"explicit_unconnected_output_normals":["J2","J4"],
            "switch_common_contacts":["2","5"],"switch_connected_contacts":["1","4"],
            "switch_open_contacts":["3","6"],"bus_connector_unused_5v_pin":"6",
            "source_certified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


def negative_controls(xml):
    results=[]
    for label,ref,pin,dest in (("feedback_before_resistor","U1","9","Net-(R3-Pad1)"),
                               ("input_normal","J1","TN","IN-CV"),
                               ("bus_switch_bypass","SW1","3","OUT-CV-BUS"),
                               ("mating_order","J8","5","OUT-CV-BUS"),
                               ("unused_5v","J5","6","GND")):
        root=MutableET.fromstring(xml);nets=root.findall("nets/net")
        to,=[n for n in nets if n.get("name")==dest]
        (old,node),=[(n,p) for n in nets for p in n.findall("node") if (p.get("ref"),p.get("pin"))==(ref,pin)]
        if old is to:raise ValueError("Control did not change a contact.")
        old.remove(node);to.append(node)
        try:review(MutableET.tostring(root))
        except ValueError as e:results.append({"control":label,"refused":True,"reason":str(e)})
        else:raise ValueError("Mutated contact unexpectedly accepted.")
    return results


def measure(directory):
    files=pinned(directory)
    with TemporaryDirectory() as tmp:
        p=Path(tmp);name="Bus-Driver.kicad_sch";(p/name).write_bytes(files[name])
        env=dict(os.environ)
        for k in ("XDG_CACHE_HOME","XDG_CONFIG_HOME","XDG_DATA_HOME"):
            q=p/k;q.mkdir();env[k]=str(q)
        run=subprocess.run(["kicad-cli","sch","export","netlist","--format","kicadxml","-o","fresh.xml",name],
                           cwd=p,env=env,capture_output=True,check=True,timeout=60)
        if run.stdout.strip() or run.stderr.strip() or (p/name).read_bytes()!=files[name]:
            raise ValueError("CAD changed source or emitted messages.")
        xml=(p/"fresh.xml").read_bytes();result=review(xml);result["negative_controls"]=negative_controls(xml)
        return result


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),indent=2,allow_nan=False))
