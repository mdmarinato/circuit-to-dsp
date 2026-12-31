"""Literal dual-mixer complete contact ledger, including indicator loading.

Keep all eight pot positions, four compensation caps, diode detector nodes,
LED branches, exact normalled output and power. No signal simplification,
taper assumption, or LED threshold inference.
"""
import argparse
import json
from pathlib import Path
import sys
from xml.etree import ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_mixer2_intake import pinned,export_xml
from circuit2vult.kicad_hierarchy import inspect_hierarchy_with_coverage
from circuit2vult.kicad import parse_kicad_xml

INPUTS=((1,1,1,1),(2,2,1,2),(3,3,1,3),(5,5,2,1),(6,6,2,2),(7,7,2,3))
POTS={**{f"RV{p}":{"1":"GND","2":f"IN-ATTEN-{c}-{i}","3":f"IN-{c}-{i}"} for _,p,c,i in INPUTS},
      "RV4":{"1":"GND","2":"GAIN-ATTEN-1","3":"GAIN-1"},
      "RV8":{"1":"GND","2":"GAIN-ATTEN-2","3":"GAIN-2"}}
JACKS={**{f"J{j}":{"S":"GND","T":f"IN-{c}-{i}","TN":"GND"} for j,_,c,i in INPUTS},
       "J4":{"S":"GND","T":"OUT-1","TN":"OUT-1-NORMAL"},
       "J8":{"S":"GND","T":"OUT-2","TN":"unconnected-(J8-PadTN)"}}
SIGNAL={
 "R1":("100K","IN-ATTEN-1-1","Net-(U1D--)"),"R2":("100K","IN-ATTEN-1-2","Net-(U1D--)"),
 "R3":("100K","IN-ATTEN-1-3","Net-(U1D--)"),"R4":("100K","Net-(U1D--)","GAIN-1"),
 "R5":("100K","GAIN-ATTEN-1","Net-(U1C--)"),"R6":("100K","Net-(U1C--)","Net-(D3-A)"),
 "R7":("51R","Net-(D3-A)","OUT-1"),"R8":("100K","GND","Net-(D3-K)"),
 "R12":("100K","IN-ATTEN-2-1","Net-(U1A--)"),"R13":("100K","IN-ATTEN-2-2","Net-(U1A--)"),
 "R14":("100K","IN-ATTEN-2-3","Net-(U1A--)"),"R15":("100K","OUT-1-NORMAL","Net-(U1A--)"),
 "R16":("100K","Net-(U1A--)","GAIN-2"),"R17":("100K","GAIN-ATTEN-2","Net-(U1B--)"),
 "R18":("100K","Net-(U1B--)","Net-(D5-A)"),"R19":("51R","Net-(D5-A)","OUT-2"),
 "R20":("100K","GND","Net-(D5-K)"),
 "C9":("5P6","Net-(U1D--)","GAIN-1"),"C10":("5P6","Net-(U1C--)","Net-(D3-A)"),
 "C12":("5P6","Net-(U1A--)","GAIN-2"),"C13":("5P6","Net-(U1B--)","Net-(D5-A)"),
 "D3":("1N4148","Net-(D3-K)","Net-(D3-A)"),"D5":("1N4148","Net-(D5-K)","Net-(D5-A)"),
 "C11":("100N","Net-(D3-K)","GND"),"C14":("100N","Net-(D5-K)","GND"),
 "R24":("75K","+12V","VREF-5"),"R25":("11K","VREF-5","VREF-4"),
 "R26":("36K","VREF-4","VREF-LO"),"R27":("200R","VREF-LO","GND")
}
U1={"3":"GND","2":"Net-(U1A--)","1":"GAIN-2","5":"GND","6":"Net-(U1B--)","7":"Net-(D5-A)",
    "10":"GND","9":"Net-(U1C--)","8":"Net-(D3-A)","12":"GND","13":"Net-(U1D--)","14":"GAIN-1",
    "4":"+12V","11":"-12V"}


def review(xml):
    _,c=inspect_hierarchy_with_coverage(xml)
    if (c["components"],c["net_count"],c["declared_contact_count"],c["observed_contact_count"])!=(82,44,226,226):
        raise ValueError("Exact source population differs.")
    root=parse_kicad_xml(xml);parts={v.get("ref"):v for v in root.findall("components/comp")}
    contacts={ref:{} for ref in parts}
    for net in root.findall("nets/net"):
        for p in net.findall("node"):contacts[p.get("ref")][p.get("pin")]=net.get("name")
    if any(contacts[k]!=v for k,v in (POTS|JACKS).items()):raise ValueError("Reviewed pot/jack contacts differ.")
    if any(parts[k].findtext("value")!="100K" for k in POTS):raise ValueError("Reviewed pot total differs.")
    for k,(v,a,b) in SIGNAL.items():
        if parts[k].findtext("value")!=v or contacts[k]!={"1":a,"2":b}:raise ValueError("Reviewed component differs: "+k)
    if contacts["U1"]!=U1:raise ValueError("U1 feedback assignment differs.")
    for a,b in (("J9","J10"),("J11","J12")):
        if contacts[a]!=contacts[b] or set(contacts[a])!={str(i) for i in range(1,10)}:raise ValueError("Mating connector differs.")
    led_expected={"D1":{"1":"LED-RED-1","2":"GND","3":"LED-GREEN-1"},"D2":{"1":"LED-RED-2","2":"GND","3":"LED-GREEN-2"}}
    if any(contacts[k]!=v for k,v in led_expected.items()):raise ValueError("Indicator contacts differ.")
    ledger=[]
    for ref,v in parts.items():
        m=next((f.text for f in v.findall("fields/field") if f.get("name")=="ManufacturerPartNum"),None)
        ledger.append({"ref":ref,"value":v.findtext("value"),"manufacturer_part":m,"contacts":contacts[ref]})
    by={v["ref"]:v["manufacturer_part"] for v in ledger}
    if any(by[k]!=v for k,v in {"U1":"TL074BCN","U2":"TL074BCN","U3":"TL072BCP","D1":"WP59SURKCGKW","D2":"WP59SURKCGKW",
                                "D3":"1N4148-T50R","D5":"1N4148-T50R"}.items()):
        raise ValueError("Original signal or indicator part differs.")
    return {"scope":"original_dual_mixer_complete_declared_contact_ledger_only","coverage":c,"ledger":ledger,
            "pot_resistance_ohm":100000,"pot_positions":8,"signal_compensation_capacitors_f":[5.6e-12]*4,
            "output_normal":"J4.TN -> OUT-1-NORMAL -> R15 -> U1A negative summing node",
            "mating_pin_pairs":18,"indicator_detector_loading_retained":True,"actual_indicator_qualified":False,
            "source_certified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


def controls(xml):
    rows=[]
    for name,ref,pin,dest in (("wrong_pot_wiper","RV4","2","GND"),("out1_normal","J4","TN","GND"),
                               ("wrong_compensation_feedback","C10","2","GND"),("led_polarity","D1","1","GND"),
                               ("mating_connector","J10","8","OUT-1")):
        r=ET.fromstring(xml);nets=r.findall("nets/net")
        to,=[n for n in nets if n.get("name")==dest]
        (old,node),=[(n,p) for n in nets for p in n.findall("node") if (p.get("ref"),p.get("pin"))==(ref,pin)]
        old.remove(node);to.append(node)
        try:review(ET.tostring(r))
        except ValueError as e:rows.append({"control":name,"refused":True,"reason":str(e)})
        else:raise ValueError("Modified original unexpectedly accepted.")
    return rows


def measure(directory):
    xml,diag=export_xml(pinned(directory))
    if diag:raise ValueError("Unexpected original export diagnostic.")
    out=review(xml);out["negative_controls"]=controls(xml);return out


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),indent=2,allow_nan=False))
