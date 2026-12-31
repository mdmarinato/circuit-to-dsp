"""Review exact Wavefolder V2 contacts, complementary transistor cells and normals."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from circuit2vult.kicad import parse_kicad_xml,inspect_kicad_xml
from scripts.check_len_mixer1_intake import review_xml
from scripts.check_len_wavefolder_intake import pinned

JACKS={"J1":{"S":"GND","TN":"GND","T":"Net-(J1-PadT)"},"J2":{"S":"GND","T":"OUT-1","TN":"unconnected-(J2-PadTN)"},
       "J3":{"S":"GND","T":"Net-(J3-PadT)","TN":"OUT-1"},"J4":{"S":"GND","T":"OUT-2","TN":"unconnected-(J4-PadTN)"}}
POTS={"RV1":{"1":"GND","2":"IN-ATTEN-1","3":"Net-(R1-Pad2)"},"RV2":{"1":"GND","2":"IN-ATTEN-2","3":"Net-(R16-Pad2)"}}
OPAMPS={"U1":{"4":"+12V","11":"-12V","12":"GND","3":"GND","5":"IN-ATTEN-1","10":"IN-ATTEN-2","1":"Net-(C1-Pad1)","14":"Net-(C2-Pad1)","7":"Net-(Q1-B)","8":"Net-(Q5-B)","2":"Net-(U1A--)","6":"Net-(U1B--)","9":"Net-(U1C--)","13":"Net-(U1D--)"},
        "U2":{"8":"+12V","4":"-12V","3":"GND","5":"GND","7":"Net-(R13-Pad2)","1":"Net-(R28-Pad2)","2":"Net-(U2A--)","6":"Net-(U2B--)"}}
SIGNAL={
 "R1":("499K","Net-(J1-PadT)","Net-(R1-Pad2)"),"R2":("100K","Net-(U1B--)","GND"),"R3":("18K","Net-(U1B--)","Net-(Q1-B)"),
 "R4":("15K","+12V","Net-(Q1-E)"),"R5":("15K","Net-(Q2-E)","-12V"),"R6":("10K","Net-(Q1-C)","Net-(U1A--)"),
 "R7":("120K","Net-(U1A--)","Net-(C1-Pad1)"),"C1":("680N","Net-(C1-Pad1)","Net-(C1-Pad2)"),
 "R8":("27K","Net-(C1-Pad2)","Net-(Q3-B)"),"R9":("68K","Net-(Q3-B)","GND"),
 "R10":("15K","+12V","Net-(Q3-E)"),"R11":("15K","Net-(Q4-E)","-12V"),"R12":("10K","Net-(Q3-C)","Net-(U2B--)"),
 "R13":("200K","Net-(U2B--)","Net-(R13-Pad2)"),"R14":("1K","Net-(R13-Pad2)","Net-(C3-Pad1)"),
 "C3":("10U","Net-(C3-Pad1)","OUT-1"),"R15":("100K","OUT-1","GND"),
 "R16":("499K","Net-(J3-PadT)","Net-(R16-Pad2)"),"R17":("100K","Net-(U1C--)","GND"),"R18":("18K","Net-(U1C--)","Net-(Q5-B)"),
 "R19":("15K","+12V","Net-(Q5-E)"),"R20":("15K","Net-(Q6-E)","-12V"),"R21":("10K","Net-(Q5-C)","Net-(U1D--)"),
 "R22":("120K","Net-(U1D--)","Net-(C2-Pad1)"),"C2":("680N","Net-(C2-Pad1)","Net-(C2-Pad2)"),
 "R23":("27K","Net-(C2-Pad2)","Net-(Q7-B)"),"R24":("68K","Net-(Q7-B)","GND"),
 "R25":("15K","+12V","Net-(Q7-E)"),"R26":("15K","Net-(Q8-E)","-12V"),"R27":("10K","Net-(Q7-C)","Net-(U2A--)"),
 "R28":("200K","Net-(U2A--)","Net-(R28-Pad2)"),"R29":("1K","Net-(R28-Pad2)","Net-(C4-Pad1)"),
 "C4":("10U","Net-(C4-Pad1)","OUT-2"),"R30":("100K","OUT-2","GND")}

def review(xml):
    observed=inspect_kicad_xml(xml);c=review_xml(xml)
    if observed!={"components":60,"nets":43,"pin_contacts":172} or c["declared_unit_contacts"]!=172 or c["declared_missing_from_xml"] or c["observed_without_unit_declaration"] or c["explicitly_excluded_refs"]!=["A101"]:
        raise ValueError("Exact source population differs.")
    root=parse_kicad_xml(xml);parts={v.get("ref"):v for v in root.findall("components/comp")};contacts={ref:{} for ref in parts}
    for net in root.findall("nets/net"):
        for p in net.findall("node"):contacts[p.get("ref")][p.get("pin")]=net.get("name")
    for ref,expected in (JACKS|POTS|OPAMPS).items():
        if contacts[ref]!=expected:raise ValueError("Reviewed normal, gain or op-amp contacts differ: "+ref)
    for ref,(value,a,b) in SIGNAL.items():
        if parts[ref].findtext("value")!=value or contacts[ref]!={"1":a,"2":b}:raise ValueError("Exact signal component differs: "+ref)
    def manufacturer(ref):return next((f.text for f in parts[ref].findall("fields/field") if f.get("name")=="ManufacturerPartNum"),None)
    cells=[]
    for n in (1,3,5,7):
        p,q=f"Q{n}",f"Q{n+1}";b=f"Net-(Q{n}-B)";collector=f"Net-(Q{n}-C)"
        if parts[p].findtext("value")!="2N3906" or parts[q].findtext("value")!="2N3904" or manufacturer(p)!="2N3906TAR" or manufacturer(q)!="2N3904 PBFREE" or contacts[p]!={"1":f"Net-(Q{n}-E)","2":b,"3":collector} or contacts[q]!={"1":f"Net-(Q{n+1}-E)","2":b,"3":collector}:
            raise ValueError("Reviewed complementary transistor cell differs.")
        cells.append({"pnp":p,"npn":q,"shared_base":b,"shared_collector":collector,"emitter_pins_separate":True})
    if manufacturer("U1")!="TL074BCN" or manufacturer("U2")!="TL072BCP":raise ValueError("Reviewed op-amp part differs.")
    for p in POTS:
        if parts[p].findtext("value")!="100K" or manufacturer(p)!="RD901F-*":raise ValueError("Reviewed potentiometer differs.")
    mating={"1":"GND","2":"IN-ATTEN-1","3":"GND","4":"IN-ATTEN-2","5":"GND","6":"OUT-1","7":"GND","8":"OUT-2","9":"GND"}
    if contacts["J102"]!=mating or contacts["J103"]!=mating:raise ValueError("Mating connector differs.")
    powerp={"1":"-12V","2":"-12V","3":"GND","4":"GND","5":"GND","6":"GND","7":"GND","8":"GND","9":"+12V","10":"+12V"}
    if contacts["J101"]!=powerp or contacts["A101"]:raise ValueError("Original power/pinless contact differs.")
    for i in range(101,107):
        ref=f"C{i}";expected={"1":"+12V","2":"GND"} if i%2 else {"1":"GND","2":"-12V"}
        if contacts[ref]!=expected or parts[ref].findtext("value")!=("10U" if i<103 else "100N"):raise ValueError("Original rail capacitor differs.")
    ledger=[{"ref":ref,"value":p.findtext("value"),"manufacturer_part":manufacturer(ref),"contacts":contacts[ref]} for ref,p in parts.items()]
    return {"scope":"pinned_wavefolder_v2_declared_contact_ledger_only","coverage":c,"ledger":ledger,
            "complementary_cells":cells,"channel_2_input_normal":"J3.TN -> OUT-1","mating_pin_pairs":9,
            "source_certified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

def controls(xml):
    rows=[]
    for label,ref,pin,dest in (("wrong_input_normal","J3","TN","GND"),("wrong_pot_wiper","RV1","2","GND"),
      ("shared_collector_broken","Q2","3","GND"),("wrong_opamp_feedback","U1","2","GND"),
      ("wrong_coupling","C3","2","GND"),("wrong_mating","J103","2","GND")):
        root=ET.fromstring(xml);nets=root.findall("nets/net");to,=[n for n in nets if n.get("name")==dest]
        (old,node),=[(n,p) for n in nets for p in n.findall("node") if (p.get("ref"),p.get("pin"))==(ref,pin)]
        old.remove(node);to.append(node)
        try:review(ET.tostring(root))
        except ValueError as e:rows.append({"control":label,"refused":True,"reason":str(e)})
        else:raise ValueError("Changed literal contact unexpectedly accepted.")
    return rows
def measure(directory):
    files=pinned(directory)
    with TemporaryDirectory() as tmp:
        p=Path(tmp);name="Wavefolder.kicad_sch";(p/name).write_bytes(files[name])
        env=dict(os.environ)
        for k in ("XDG_CACHE_HOME","XDG_CONFIG_HOME","XDG_DATA_HOME"):
            q=p/k;q.mkdir();env[k]=str(q)
        r=subprocess.run(["kicad-cli","sch","export","netlist","--format","kicadxml","-o","fresh.xml",name],cwd=p,env=env,capture_output=True,check=True,timeout=60)
        if r.stdout.strip() or r.stderr.strip() or (p/name).read_bytes()!=files[name]:raise ValueError("Original CAD export differs.")
        xml=(p/"fresh.xml").read_bytes();result=review(xml);result["negative_controls"]=controls(xml);return result
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory),indent=2,allow_nan=False))
