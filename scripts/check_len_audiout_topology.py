"""Literal complete stereo Audiout ledger, no load or amplifier substitutions."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
from xml.etree import ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_audiout_intake import pinned,export_xml
from circuit2vult.kicad_hierarchy import inspect_hierarchy_with_coverage
from circuit2vult.kicad import parse_kicad_xml

JACKS={"J1":{"S":"GND","TN":"GND","T":"IN-LEFT"},
       "J2":{"S":"GND","TN":"IN-LEFT","T":"IN-RIGHT"},
       "J3":{"S":"GND","T":"OUT-PHONES-LEFT","R":"OUT-PHONES-RIGHT"},
       "J4":{"S":"GND","T":"OUT-LINE-LEFT-POS","R":"OUT-LINE-LEFT-NEG"},
       "J5":{"S":"GND","T":"OUT-LINE-RIGHT-POS","R":"OUT-LINE-RIGHT-NEG"}}
POTS={"RV1":{"1":"GND","4":"GND","2":"PHONES-ATTEN-LEFT","5":"PHONES-ATTEN-RIGHT","3":"PHONES-LEFT","6":"PHONES-RIGHT"},
      "RV2":{"1":"GND","4":"GND","2":"LINE-ATTEN-LEFT","5":"LINE-ATTEN-RIGHT","3":"LINE-LEFT","6":"LINE-RIGHT"}}
AMPLIFIERS={
    "U2":{"8":"+12V","4":"-12V","3":"GND","5":"GND","2":"Net-(U2A--)","6":"Net-(U2B--)","1":"PHONES-LEFT","7":"PHONES-RIGHT"},
    "U3":{"4":"+12V","11":"-12V","10":"GND","3":"GND","8":"Net-(R10-Pad1)","1":"Net-(R15-Pad2)","7":"Net-(R16-Pad2)","14":"Net-(R18-Pad2)",
          "2":"Net-(U3A--)","5":"Net-(U3B-+)","6":"Net-(U3B--)","9":"Net-(U3C--)","12":"Net-(U3D-+)","13":"Net-(U3D--)"},
    "U4":{"8":"+5V","4":"GND","1":"Net-(C18-Pad1)","7":"Net-(C19-Pad1)","3":"Net-(U4A-+)","5":"Net-(U4A-+)","2":"Net-(U4A--)","6":"Net-(U4B--)"}
}
POWER={"1":"-12V","2":"-12V","3":"GND","4":"GND","5":"GND","6":"GND","7":"GND","8":"GND",
       "9":"+12V","10":"+12V","11":"+5V","12":"+5V","13":"unconnected-(J8-CV-Pad13)","14":"unconnected-(J8-Pad14)","15":"unconnected-(J8-GATE-Pad15)","16":"unconnected-(J8-Pad16)"}
SIGNAL={
    "C9":("10U","Net-(C9-Pad1)","IN-LEFT"),"C10":("10U","Net-(C10-Pad1)","IN-RIGHT"),
    "R1":("150K","Net-(U2A--)","Net-(C9-Pad1)"),"R2":("150K","Net-(U2B--)","Net-(C10-Pad1)"),
    "R3":("47K","PHONES-LEFT","Net-(U2A--)"),"R4":("47K","PHONES-RIGHT","Net-(U2B--)"),
    "C11":("47P","PHONES-LEFT","Net-(U2A--)"),"C12":("47P","PHONES-RIGHT","Net-(U2B--)"),
    "R29":("10K","LINE-LEFT","PHONES-LEFT"),"R30":("10K","LINE-RIGHT","PHONES-RIGHT"),
    "R5":("10K","Net-(U3A--)","LINE-ATTEN-RIGHT"),"R6":("10K","Net-(U3B-+)","LINE-ATTEN-RIGHT"),
    "R7":("10K","Net-(U3C--)","LINE-ATTEN-LEFT"),"R8":("10K","Net-(U3D-+)","LINE-ATTEN-LEFT"),
    "R9":("43K2","Net-(R15-Pad2)","Net-(U3A--)"),"R10":("43K2","Net-(R10-Pad1)","Net-(U3C--)"),
    "R31":("10K","Net-(U3B--)","GND"),"R32":("10K","Net-(U3D--)","GND"),
    "R33":("33K2","Net-(R16-Pad2)","Net-(U3B--)"),"R34":("33K2","Net-(R18-Pad2)","Net-(U3D--)"),
    "R15":("100R","OUT-LINE-RIGHT-POS","Net-(R15-Pad2)"),"R16":("100R","OUT-LINE-RIGHT-NEG","Net-(R16-Pad2)"),
    "R17":("100R","OUT-LINE-LEFT-POS","Net-(R10-Pad1)"),"R18":("100R","OUT-LINE-LEFT-NEG","Net-(R18-Pad2)"),
    "R19":("100K","+5V","Net-(U4A-+)"),"R20":("100K","Net-(U4A-+)","GND"),"C15":("1U","Net-(U4A-+)","GND"),
    "C16":("4U7","Net-(C16-Pad1)","PHONES-ATTEN-LEFT"),"C17":("4U7","Net-(C17-Pad1)","PHONES-ATTEN-RIGHT"),
    "R21":("3K9","Net-(U4A--)","Net-(C16-Pad1)"),"R22":("3K9","Net-(U4B--)","Net-(C17-Pad1)"),
    "R23":("3K9","Net-(C18-Pad1)","Net-(U4A--)"),"R24":("3K9","Net-(C19-Pad1)","Net-(U4B--)"),
    "C18":("220U","Net-(C18-Pad1)","OUT-PHONES-LEFT"),"C19":("220U","Net-(C19-Pad1)","OUT-PHONES-RIGHT"),
    "C1":("10U","+12V","GND"),"C2":("10U","GND","-12V"),"C3":("10U","+5V","GND"),
    "C4":("100N","+12V","GND"),"C5":("100N","GND","-12V"),"C6":("100N","+5V","GND"),
    "C7":("100N","+12V","GND"),"C8":("100N","GND","-12V"),
    "R11":("100K","IN-LEFT","GND"),"R12":("100K","IN-RIGHT","GND"),
}
MATE={"1":"PHONES-ATTEN-LEFT","2":"PHONES-ATTEN-RIGHT","3":"PHONES-RIGHT","4":"PHONES-LEFT",
      "6":"OUT-PHONES-RIGHT","7":"OUT-PHONES-LEFT","8":"LINE-ATTEN-RIGHT","9":"LINE-ATTEN-LEFT",
      "10":"OUT-LINE-RIGHT-POS","11":"OUT-LINE-RIGHT-NEG","12":"OUT-LINE-LEFT-POS","13":"OUT-LINE-LEFT-NEG",
      "14":"LINE-RIGHT","15":"LINE-LEFT","16":"IN-RIGHT","17":"IN-LEFT","18":"GND"}


def review(xml):
    _,c=inspect_hierarchy_with_coverage(xml)
    if (c["components"],c["net_count"],c["declared_contact_count"],c["observed_contact_count"])!=(58,47,199,199):
        raise ValueError("Exact declared source population differs.")
    root=parse_kicad_xml(xml);parts={v.get("ref"):v for v in root.findall("components/comp")}
    contacts={ref:{} for ref in parts}
    for net in root.findall("nets/net"):
        for p in net.findall("node"):contacts[p.get("ref")][p.get("pin")]=net.get("name")
    expected=JACKS|POTS|AMPLIFIERS|{"J8":POWER}
    expected.update({n:{"1":a,"2":b} for n,(_,a,b) in SIGNAL.items()})
    for ref in ("J6","J7"):expected[ref]=MATE|{"5":f"unconnected-({ref}-Pin_5-Pad5)"}
    if set(expected)!=set(parts):raise ValueError("Incomplete reviewed original component population.")
    for ref,pins in expected.items():
        if contacts[ref]!=pins:raise ValueError("Reviewed contact identity differs: "+ref)
    for ref,(value,_,_) in SIGNAL.items():
        if parts[ref].findtext("value")!=value:raise ValueError("Reviewed component value differs: "+ref)
    if any(parts[ref].findtext("value")!="100K" for ref in POTS):raise ValueError("Dual pot total differs.")
    ledger=[]
    for ref,v in sorted(parts.items()):
        manufacturer=next((f.text for f in v.findall("fields/field") if f.get("name")=="ManufacturerPartNum"),None)
        ledger.append({"ref":ref,"value":v.findtext("value"),"manufacturer_part":manufacturer,"contacts":contacts[ref]})
    by={v["ref"]:v["manufacturer_part"] for v in ledger}
    if any(by[k]!=v for k,v in {"U2":"TL072BCP","U3":"TL074BCN","U4":"LM4808MX/NOPB","RV1":"RD902F-*","RV2":"RD902F-*"}.items()):
        raise ValueError("Exact amplifier or pot part differs.")
    return {"scope":"original_audiout_complete_declared_contact_ledger_only","coverage":c,"ledger":ledger,
            "input_normal":"J2.TN -> IN-LEFT, J1.TN -> GND",
            "mating_pin_pairs":18,"connected_mating_pin_pairs":17,
            "line_output_terminal_polarity":{k:JACKS[k] for k in ("J4","J5")},
            "headphone_output_terminals":JACKS["J3"],"required_supply_nodes":["+12V","-12V","+5V","GND"],
            "pot_tracks":4,"pot_resistance_ohm":100000,"pot_taper_verified":False,
            "source_certified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


def controls(xml):
    rows=[]
    for name,ref,pin,dest in (("right_normal","J2","TN","GND"),("balanced_left_ring","J4","R","GND"),
                             ("headphone_left_coupling","C18","2","GND"),("headphone_supply","U4","8","+12V"),
                             ("changing_line_wiper","RV2","2","GND"),("mating_pin","J7","6","GND")):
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
