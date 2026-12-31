"""Complete original CEM3320 VCF contact ledger and exact subdomain binding."""
import argparse,json,sys
from pathlib import Path
from xml.etree import ElementTree as ET
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_vcf_sv_intake import pinned,export_xml,review_xml
from scripts.check_len_mixer2_intake import pinless_inventory

CEM={1:"Net-(U1A-IN)",2:"Net-(U1B-IN)",3:"GND",4:"Net-(U1B-CAP)",5:"unconnected-(U1A-CAP-Pad5)",
     6:"Net-(U1B-OUT)",7:"OUT-HP",8:"Net-(U1E-FB)",9:"Net-(U1E-Q-CTRL)",10:"unconnected-(U1D-OUT-Pad10)",
     11:"unconnected-(U1D-CAP-Pad11)",12:"Net-(U1F-FREQ-CTRL)",13:"/VEE-U1",14:"+12V",15:"OUT-LP",
     16:"Net-(U1C-CAP)",17:"Net-(U1C-IN)",18:"unconnected-(U1D-IN-Pad18)"}

def review(xml):
    cov=review_xml(xml)
    if (cov["components"],cov["nets"],cov["contacts"],cov["declared_unit_contacts"])!=(83,57,229,229) or cov["declared_missing_from_xml"] or cov["observed_without_unit_declaration"]:
        raise ValueError("Exact declared contact population differs.")
    root=ET.fromstring(xml);parts={p.get("ref"):p for p in root.findall("components/comp")};contacts={k:{} for k in parts}
    for net in root.findall("nets/net"):
        for n in net.findall("node"):contacts[n.get("ref")][n.get("pin")]=net.get("name")
    def mpn(k):return next((v.text for v in parts[k].findall("fields/field") if v.get("name")=="ManufacturerPartNum"),None)
    def expect(k,val,pins,code=None):
        if parts[k].findtext("value")!=val or contacts[k]!={str(i):n for i,n in pins.items()} or (code is not None and mpn(k)!=code):
            raise ValueError("Literal original contact/value differs: "+k)
    expect("U1","CEM3320",CEM,"3320")
    expect("U2","TL074",{1:"Net-(R16-Pad2)",2:"Net-(U2A--)",3:"GND",4:"+12V",5:"GND",6:"Net-(U2B--)",7:"Net-(C7-Pad2)",
                        8:"Net-(R11-Pad2)",9:"Net-(U2C--)",10:"GND",11:"-12V",12:"GND",13:"Net-(U2D--)",14:"Net-(R10-Pad2)"},"TL074BCN")
    expect("U3","TL072",{1:"OUT-AUDIO-LP-HP",2:"Net-(U3A--)",3:"Net-(U3A-+)",4:"-12V",5:"GND",6:"Net-(U3B--)",7:"OUT-AUDIO-BP",8:"+12V"},"TL072BCP")
    expect("RT1","1K",{2:"GND",1:CEM[12]},"LT16S102F33")
    if "RT1" not in cov["explicitly_excluded_refs"]:raise ValueError("Original thermal part board exclusion differs.")
    for ref,val,pins in (("RV6","25K",{1:"Net-(R8-Pad1)",2:"-12V",3:"-12V"}),("RV7","10K",{1:"Net-(R13-Pad2)",2:"Net-(R13-Pad2)",3:CEM[12]}),
          ("RV8","2K",{1:"Net-(R22-Pad2)",2:"-12V",3:"-12V"}),("RV1","100K",{1:"GND",2:"CV-FREQ-POT",3:"+12V"}),
          ("RV2","100K",{1:"GND",2:"CV-FREQ-MOD",3:"Net-(J3-PadT)"}),("RV3","100K",{1:"+12V",2:"CV-RES-POT",3:"GND"}),
          ("RV4","100K",{1:"CV-RES-MOD-P",2:"Net-(J4-PadT)",3:"CV-RES-MOD-N"}),("RV5","100K",{1:"OUT-LP",2:"OUT-LP-HP",3:"OUT-HP"}),
          ("C8","10P",{1:CEM[1],2:CEM[7]}),("C11","18P",{1:CEM[1],2:CEM[15]}),("C12","150P",{1:CEM[4],2:"GND"}),
          ("C14","150P",{1:CEM[16],2:"GND"}),("C13","4U7",{1:CEM[6],2:"/OUT-BP"}),("C15","4U7",{1:"OUT-LP-HP",2:"Net-(U3A-+)"}),
          ("R22","680R",{1:CEM[13],2:"Net-(R22-Pad2)"}),("R23","100K",{1:CEM[7],2:CEM[2]}),
          ("R25","100K",{1:CEM[6],2:CEM[17]}),("R31","1K",{1:"Net-(J5-PadT)",2:"OUT-AUDIO-LP-HP"}),
          ("R32","1K",{1:"Net-(J6-PadT)",2:"OUT-AUDIO-BP"}),("JP1","CV-BUS",{1:"GND",2:"IN-CV-BUS",3:"Net-(J9-CV)"})):
        expect(ref,val,pins)
    for ref,tip,normal in (("J1","IN-AUDIO","GND"),("J2","CV-FREQ-1VOCT","IN-CV-BUS"),("J3","Net-(J3-PadT)","GND"),("J4","Net-(J4-PadT)","GND"),
                           ("J5","Net-(J5-PadT)","unconnected-(J5-PadTN)"),("J6","Net-(J6-PadT)","unconnected-(J6-PadTN)")):
        expect(ref,"WQP-PJ398",{"S":"GND","T":tip,"TN":normal})
    if len(contacts["J10"])!=15 or contacts["J10"]!=contacts["J11"]:raise ValueError("Exact mating connector differs.")
    return {"scope":"original_CEM3320_VCF_SV_literal_contact_ledger","coverage":cov,"ledger":[{"ref":k,"value":p.findtext("value"),"manufacturer_part":mpn(k),"contacts":contacts[k]} for k,p in parts.items()],
            "pinless_components":pinless_inventory(xml),"mating_contact_pairs":15,"CEM3320_pin_coverage":len(CEM),
            "RT1_board_excluded_connected_in_schematic":True,"source_certified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

def controls(xml):
    rows=[]
    for label,ref,pin,target in (("wrong_CEM_frequency","U1","12","GND"),("wrong_LP_HP_morph","RV5","1","OUT-HP"),
                                ("wrong_thermal","RT1","1","GND"),("wrong_resonance_mod","RV4","3","GND"),
                                ("wrong_B_P_cap","C12","1","GND"),("wrong_CV_normal","J2","TN","GND"),
                                ("wrong_mating","J11","9","GND")):
        r=ET.fromstring(xml);nets=r.findall("nets/net");dest,=[n for n in nets if n.get("name")==target]
        old,node=next((g,n) for g in nets for n in g.findall("node") if (n.get("ref"),n.get("pin"))==(ref,pin))
        old.remove(node);dest.append(node)
        try:review(ET.tostring(r))
        except ValueError as e:rows.append({"control":label,"refused":True,"reason":str(e)})
        else:raise ValueError("Changed original contact accepted.")
    return rows

def measure(directory):
    x,_=export_xml(pinned(directory));r=review(x);r["negative_controls"]=controls(x);return r

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory),indent=2,allow_nan=False))
