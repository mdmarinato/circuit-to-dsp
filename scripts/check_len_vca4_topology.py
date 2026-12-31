"""Complete Quad VCA literal source contacts, channel and jack normal map."""
import argparse,json,sys
from pathlib import Path
from xml.etree import ElementTree as ET
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_vca4_intake import pinned,export_xml,review_xml
from scripts.check_len_mixer2_intake import pinless_inventory

SSI={1:"Net-(U2E-MODE)",2:"Net-(U2A-IN1)",3:"Net-(U2A-VC1)",4:"SSI2164-OUT-1",5:"SSI2164-OUT-2",6:"Net-(U2B-VC2)",7:"Net-(U2B-IN2)",8:"GND",
     9:"-12V",10:"Net-(U2C-IN3)",11:"Net-(U2C-VC3)",12:"SSI2164-OUT-3",13:"SSI2164-OUT-4",14:"Net-(U2D-VC4)",15:"Net-(U2D-IN4)",16:"+12V"}
CV_TIPS=("Net-(J1-PadT)","IN-CV-2","Net-(J10-PadTN)","Net-(J10-PadT)")

def review(xml):
    cov=review_xml(xml)
    if (cov["components"],cov["nets"],cov["contacts"],cov["declared_unit_contacts"])!=(119,83,398,398) or cov["declared_missing_from_xml"] or cov["observed_without_unit_declaration"]:
        raise ValueError("Exact source contact population differs.")
    root=ET.fromstring(xml);parts={p.get("ref"):p for p in root.findall("components/comp")};contacts={k:{} for k in parts}
    for net in root.findall("nets/net"):
        for n in net.findall("node"):contacts[n.get("ref")][n.get("pin")]=net.get("name")
    def mpn(k):return next((v.text for v in parts[k].findall("fields/field") if v.get("name")=="ManufacturerPartNum"),None)
    def expect(k,val,pins,code=None):
        if parts[k].findtext("value")!=val or contacts[k]!={str(i):n for i,n in pins.items()} or (code is not None and mpn(k)!=code):
            raise ValueError("Original channel contact/value differs: "+k)
    expect("U2","SSI2164",SSI,"SSI2164")
    expect("U1","LM4040",{1:"+5VREF",2:"GND"},"LM4040BIZ-5.0/NOPB")
    expect("R1","1K",{1:"+5VREF",2:"+12V"});expect("R4","12K",{1:SSI[1],2:"+12V"})
    for ch,((rin,rsnub,csnub,rl,rcv,rf,rplus,rground,rtrans,ctrans),unit) in enumerate(zip(
           ((5,7,13,9,10,13,2,50,15,15),(6,8,14,11,12,14,3,51,16,16),
            (26,28,17,29,30,34,52,54,36,19),(27,31,18,32,33,35,53,55,37,20)),"ABDC"),1):
        chip="ABCD"[ch-1];inp=f"Net-(U2{chip}-IN{ch})";cv=f"Net-(U2{chip}-VC{ch})"
        m=f"Net-(U3{unit}--)";plus=f"Net-(U3{unit}-+)";trans=f"Net-(C{ctrans}-Pad1)"
        expect(f"J{3*ch-2}","WQP-PJ398",{"S":"GND","T":CV_TIPS[ch-1],"TN":CV_TIPS[ch-2] if ch>1 else "GND"})
        expect(f"J{3*ch-1}","WQP-PJ398",{"S":"GND","T":f"IN-{ch}","TN":"GND"})
        expect(f"J{3*ch}","WQP-PJ398",{"S":"GND","T":f"OUT-{ch}","TN":f"OUT-{ch}-NORMAL" if ch<4 else "unconnected-(J12-PadTN)"})
        expect(f"RV{2*ch-1}","100K",{1:"GND",2:f"LEVEL-{ch}",3:"+5VREF"})
        expect(f"RV{2*ch}","100K",{1:"GND",2:f"CV-ATTEN-{ch}",3:CV_TIPS[ch-1]})
        expect(f"R{rin}","49K9",{1:inp,2:f"IN-{ch}"})
        expect(f"R{rsnub}","220R",{1:inp,2:f"Net-(C{csnub}-Pad1)"})
        expect(f"C{csnub}","1N2",{1:f"Net-(C{csnub}-Pad1)",2:"GND"})
        expect(f"R{rl}","75K",{1:m,2:f"LEVEL-{ch}"});expect(f"R{rcv}","150K",{1:m,2:f"CV-ATTEN-{ch}"})
        expect(f"R{rf}","60K1",{1:cv,2:m});expect(f"R{rplus}","25K5",{1:"+5VREF",2:plus});expect(f"R{rground}","11K",{1:plus,2:"GND"})
        expect(f"R{rtrans}","20K",{1:trans,2:f"SSI2164-OUT-{ch}"});expect(f"C{ctrans}","100P",{1:trans,2:f"SSI2164-OUT-{ch}"})
    # Three connector layers; explicitly distinguish unused stack contacts.
    pairs=[]
    for a,b in (("J13","J14"),("J15","J16"),("J18","J19")):
        if set(contacts[a])!=set(contacts[b]):raise ValueError("Original mating pin population differs.")
        matched=[pin for pin in contacts[a] if contacts[a][pin]==contacts[b][pin]]
        unused=[pin for pin in contacts[a] if contacts[a][pin].startswith("unconnected-") or contacts[b][pin].startswith("unconnected-")]
        if set(matched)|set(unused)!=set(contacts[a]) or set(matched)&set(unused):raise ValueError("Unexpected original mating partition.")
        pairs.append({"references":[a,b],"matched_pin_count":len(matched),"unused_or_one_sided_pins":sorted(unused,key=int)})
    if [(v["matched_pin_count"],len(v["unused_or_one_sided_pins"])) for v in pairs]!=[(23,1),(16,8),(4,0)]:
        raise ValueError("Original mating counts differ.")
    return {"scope":"original_SSI2164_quad_VCA_literal_source_ledger","coverage":cov,"ledger":[{"ref":k,"value":p.findtext("value"),"manufacturer_part":mpn(k),"contacts":contacts[k]} for k,p in parts.items()],
        "pinless_components":pinless_inventory(xml),"SSI2164_pin_count":16,"mating_pairs":pairs,"cv_normal_chain_tips":CV_TIPS,
        "output_normals":[f"OUT-{ch}-NORMAL" for ch in range(1,4)],
        "source_certified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

def negatives(xml):
    rows=[]
    for label,ref,pin,target in (("wrong_control_pin","U2","14","GND"),("wrong_cv_normal","J7","TN","GND"),
        ("wrong_output_normal","J6","TN","GND"),("wrong_current_feedback","C19","2","GND"),
        ("wrong_stack_pin","J18","4","GND"),("wrong_level_reference","RV7","3","GND")):
        r=ET.fromstring(xml);nets=r.findall("nets/net");dest,=[n for n in nets if n.get("name")==target]
        old,node=next((g,n) for g in nets for n in g.findall("node") if (n.get("ref"),n.get("pin"))==(ref,pin));old.remove(node);dest.append(node)
        try:review(ET.tostring(r))
        except ValueError as e:rows.append({"control":label,"refused":True,"reason":str(e)})
        else:raise ValueError("Altered source accepted.")
    return rows

def measure(directory):
    xml,_=export_xml(pinned(directory));r=review(xml);r["negative_controls"]=negatives(xml);return r
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory),indent=2,allow_nan=False))
