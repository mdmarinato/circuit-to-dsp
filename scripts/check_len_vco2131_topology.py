"""Original SSI2131 analog VCO literal contact ledger and critical seams."""
import argparse,json,sys
from pathlib import Path
from xml.etree import ElementTree as ET
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_vco2131_intake import pinned,export_xml,review_xml
from scripts.check_len_mixer2_intake import pinless_inventory

SSI={1:"Net-(U4-SAW)",2:"Net-(U4-PULSE)",3:"PWM-2131",4:"Net-(U4-TRI)",
    5:"Net-(U4-HF-TRACK)",6:"EXPO-FREQ-2131",7:"-5V",8:"Net-(U4-TCAP)",
    9:"GND",10:"GND",11:"Net-(U4-SYNC-S)",12:"Net-(U4-LIN-FREQ)",
    13:"Net-(U4-EXPO-SCALE)",14:"VREF+",15:"Net-(U4-BW-COMP)",16:"+5V"}
FLIP={1:"GND",2:"GND",3:"GND",4:"GND",5:"unconnected-(U8A-Q-Pad5)",
      6:"unconnected-(U8A-~{Q}-Pad6)",7:"GND",8:"Net-(U8B-D)",9:"Net-(U8B-Q)",
      10:"+5V",11:"Net-(D3-K)",12:"Net-(U8B-D)",13:"+5V",14:"+5V"}


def review(xml):
    cov=review_xml(xml)
    if (cov["components"],cov["nets"],cov["contacts"],cov["declared_unit_contacts"])!=(111,87,360,360) or cov["declared_missing_from_xml"] or cov["observed_without_unit_declaration"]:
        raise ValueError("Exact contact population differs.")
    root=ET.fromstring(xml);parts={p.get("ref"):p for p in root.findall("components/comp")};contacts={k:{} for k in parts}
    for n in root.findall("nets/net"):
        for v in n.findall("node"):contacts[v.get("ref")][v.get("pin")]=n.get("name")
    def mpn(k):return next((v.text for v in parts[k].findall("fields/field") if v.get("name")=="ManufacturerPartNum"),None)
    def expect(k,val,pins,code=None):
        if parts[k].findtext("value")!=val or contacts[k]!={str(i):n for i,n in pins.items()} or (code is not None and mpn(k)!=code):
            raise ValueError("Original critical signal contact/value differs: "+k)
    expect("U4","SSI2131",SSI,"SSI2131")
    expect("U8","SN74HCS74",FLIP,"SN74HCS74DR")
    expect("U1","L78L05",{1:"+5V",2:"GND",3:"+12V"},"L78L05ACZ-AP")
    expect("U2","L79L05",{1:"GND",2:"-12V",3:"-5V"},"L79L05ACZ")
    expect("U3","LM4040",{1:"VREF+",2:"GND"},"LM4040C25ILP")
    expect("R1","470R",{1:"VREF+",2:"+5V"})
    expect("R29","270R",{1:SSI[15],2:"Net-(C13-Pad2)"},"MFR-12FTF52-470R")
    expect("C13","10N",{1:"GND",2:"Net-(C13-Pad2)"})
    expect("C14","3N9",{1:SSI[8],2:"GND"})
    expect("C12","10N",{1:"IN-SYNC",2:SSI[11]})
    expect("R28","499K",{1:SSI[12],2:"VREF+"})
    expect("R30","100K",{1:"OUT-TRI",2:"Net-(D3-K)"})
    expect("D3","1N5711",{1:"Net-(D3-K)",2:"GND"})
    expect("D1","1N5711",{1:"VREF+",2:"PWM-2131"})
    expect("D2","1N5711",{1:"PWM-2131",2:"GND"})
    expect("JP1","CV-BUS",{1:"Net-(J9-CV)",2:"CV-FREQ-BUS",3:"GND"})
    expect("SW5","ON_OFF_ON",{1:"GND",2:"CV-FREQ-OCTAVE",3:"VREF+"})
    expect("RV9","5K",{1:"VREF+",2:"Net-(R27-Pad1)",3:"Net-(R27-Pad1)"})
    expect("RV10","5K",{1:"GND",2:"Net-(R26-Pad1)",3:SSI[5]})
    expect("RV11","5K",{1:"GND",2:"Net-(R23-Pad2)",3:"VREF+"})
    for jack,tip,normal in (("J1","CV-FREQ-1VOCT","CV-FREQ-BUS"),("J2","Net-(J2-PadT)","unconnected-(J2-PadTN)"),
        ("J3","CV-FREQ-MOD-IN","GND"),("J4","Net-(J4-PadT)","unconnected-(J4-PadTN)"),("J5","CV-PW-MOD-IN","GND"),
        ("J6","Net-(J6-PadT)","unconnected-(J6-PadTN)"),("J7","IN-SYNC","GND"),("J8","Net-(J8-PadT)","unconnected-(J8-PadTN)")):
        expect(jack,"WQP-PJ398",{"T":tip,"TN":normal,"S":"GND"})
    for unit,chip,out,rin,rref,rg,rf,series,jack in (("C",SSI[1],"OUT-SAW",31,32,39,43,3,2),
          ("D",SSI[2],"OUT-PULSE",33,34,40,44,7,6),("B",SSI[4],"OUT-TRI",35,36,41,45,4,4)):
        expect(f"R{rin}","9K",{1:f"Net-(U7{unit}--)",2:chip})
        expect(f"R{rref}","36K",{1:f"Net-(U7{unit}-+)",2:"VREF+"})
        expect(f"R{rg}","24K",{1:f"Net-(U7{unit}-+)",2:"GND"})
        expect(f"R{rf}","36K",{1:out,2:f"Net-(U7{unit}--)"})
        expect(f"R{series}","1K",{1:out,2:f"Net-(J{jack}-PadT)"})
    expect("R37","18K",{1:"Net-(U6C--)",2:"Net-(U8B-Q)"})
    expect("R38","18K",{1:"Net-(U6C-+)",2:"VREF+"})
    expect("R42","36K",{1:"Net-(U6C-+)",2:"GND"})
    expect("R46","36K",{1:"OUT-SUB",2:"Net-(U6C--)"})
    expect("R9","1K",{1:"OUT-SUB",2:"Net-(J8-PadT)"})
    pairs=[]
    for a,b in (("J10","J16"),("J11","J17"),("J12","J14"),("J13","J15")):
        if set(contacts[a])!=set(contacts[b]):raise ValueError("Original connector pin population differs.")
        matched=[p for p in contacts[a] if contacts[a][p]==contacts[b][p]]
        unused=[p for p in contacts[a] if contacts[a][p].startswith("unconnected-") or contacts[b][p].startswith("unconnected-")]
        if set(matched)|set(unused)!=set(contacts[a]) or set(matched)&set(unused):raise ValueError("Unexpected connector partition.")
        pairs.append({"references":[a,b],"matched_pin_count":len(matched),"unused_or_one_sided_pins":sorted(unused,key=int)})
    if [(x["matched_pin_count"],len(x["unused_or_one_sided_pins"])) for x in pairs]!=[(7,4),(10,0),(8,3),(5,5)]:
        raise ValueError("Original connector counts differ.")
    return {"scope":"original_SSI2131_VCO_literal_contact_ledger","coverage":cov,
            "ledger":[{"ref":k,"value":p.findtext("value"),"manufacturer_part":mpn(k),"contacts":contacts[k]} for k,p in parts.items()],
            "pinless_components":pinless_inventory(xml),"SSI2131_pins":16,"SN74HCS74_pins":14,
            "declared_connector_pin_comparisons":pairs,
            "bandwidth_compensation_value_part_conflict":{"reference":"R29","display_value":"270R","part_code":"MFR-12FTF52-470R","installed_value_verified":False},
            "source_certified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


def negatives(xml):
    rows=[]
    for label,ref,pin,target in (("wrong_chip_expo","U4","6","GND"),("wrong_sub_feedback","U8","12","GND"),
         ("wrong_CV_bus","J1","TN","GND"),("wrong_PWM_clamp","D1","1","GND"),("wrong_sync","C12","2","GND"),
         ("wrong_saw_output","R43","1","OUT-TRI"),("wrong_stack_sub","J17","7","GND")):
        r=ET.fromstring(xml);nets=r.findall("nets/net");dest,=[n for n in nets if n.get("name")==target]
        old,node=next((g,n) for g in nets for n in g.findall("node") if (n.get("ref"),n.get("pin"))==(ref,pin))
        old.remove(node);dest.append(node)
        try:review(ET.tostring(r))
        except ValueError as e:rows.append({"control":label,"refused":True,"reason":str(e)})
        else:raise ValueError("Altered source accepted.")
    return rows


def measure(directory):
    xml,_=export_xml(pinned(directory));r=review(xml);r["negative_controls"]=negatives(xml);return r

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory),indent=2,allow_nan=False))
