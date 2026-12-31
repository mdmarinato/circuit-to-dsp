"""Exact historical two-channel v1 folding-stage ledger and conditional normals."""
import argparse,csv,io,json,sys
from pathlib import Path
from xml.etree import ElementTree as ET
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_wavefolder_v1_intake import pinned
from scripts.check_len_wavefolder_v1_board import export_xml
from scripts.check_len_mixer1_intake import review_xml

def review(xml):
    cov=review_xml(xml)
    if (cov["components"],cov["nets"],cov["contacts"],cov["declared_unit_contacts"])!=(62,77,206,206):raise ValueError("Original v1 source population differs")
    root=ET.fromstring(xml);parts={p.get("ref"):p for p in root.findall("components/comp")};contacts={k:{}for k in parts};functions={}
    for net in root.findall("nets/net"):
        for n in net.findall("node"):
            k=n.get("ref");pin=n.get("pin");contacts[k][pin]=net.get("name");functions[k,pin]=n.get("pinfunction")
    def mpn(k):return next((v.text for v in parts[k].findall("fields/field")if v.get("name")=="ManufacturerPartNum"),None)
    def expect(k,val,pins,part=None):
        if parts[k].findtext("value")!=val or contacts[k]!={str(i):v for i,v in pins.items()}or(part is not None and mpn(k)!=part):
            raise ValueError("Original v1 critical contact/value differs: "+k)
    expect("U1","TL074",{1:"Net-(Q1-B)",2:"Net-(U1A--)",3:"IN-ATTEN-1",4:"+12V",5:"GND",6:"Net-(U1B--)",
        7:"Net-(C7-Pad2)",8:"Net-(Q3-B)",9:"Net-(U1C--)",10:"IN-ATTEN-2",11:"-12V",12:"GND",13:"Net-(U1D--)",14:"Net-(C8-Pad2)"},"TL074BCN")
    expect("U2","TL072",{1:"Net-(R23-Pad1)",2:"Net-(U2A--)",3:"GND",4:"-12V",5:"GND",6:"Net-(U2B--)",7:"Net-(R24-Pad1)",8:"+12V"},"TL072BCP")
    for i in (1,3,5,7):
        B=f"Net-(Q{i}-B)";C=f"Net-(Q{i}-C)"
        expect(f"Q{i}","2N3906",{1:f"Net-(Q{i}-E)",2:B,3:C},"2N3906TAR")
        expect(f"Q{i+1}","2N3904",{1:f"Net-(Q{i+1}-E)",2:B,3:C},"2N3904 PBFREE")
        for q in(i,i+1):
            if [functions[f"Q{q}",str(j)]for j in(1,2,3)]!=["E_1","B_2","C_3"]:raise ValueError("Original transistor pin function differs")
    channels=[]
    for i in (1,2):
        q1=2*i-1;q2=q1+4;b1=f"Net-(Q{q1}-B)";b2=f"Net-(Q{q2}-B)"
        fold1=f"Net-(Q{q1}-C)";fold2=f"Net-(Q{q2}-C)";pre=f"Net-(U1{('A','C')[i-1]}--)";post=f"Net-(U1{('B','D')[i-1]}--)"
        c7=f"C{6+i}";a=f"Net-({c7}-Pad1)";b=f"Net-({c7}-Pad2)"
        inv=f"Net-(U2{('A','B')[i-1]}--)";opout=f"Net-(R{22+i}-Pad1)";outcap=f"Net-(C{8+i}-Pad1)"
        expect(f"R{i}","499K",{1:f"IN-POT-HI-{i}",2:f"IN-{i}"})
        expect(f"R{2+i}","18K",{1:b1,2:pre});expect(f"R{26+i}","100K",{1:pre,2:"GND"})
        expect(f"R{3+2*i}","15K",{1:"+12V",2:f"Net-(Q{q1}-E)"})
        expect(f"R{4+2*i}","15K",{1:f"Net-(Q{q1+1}-E)",2:"-12V"})
        expect(f"R{8+i}","10K",{1:post,2:fold1});expect(f"R{10+i}","120K",{1:b,2:post})
        expect(c7,"680N",{1:a,2:b});expect(f"R{12+i}","27K",{1:b2,2:a});expect(f"R{14+i}","68K",{1:b2,2:"GND"})
        expect(f"R{15+2*i}","15K",{1:"+12V",2:f"Net-(Q{q2}-E)"})
        expect(f"R{16+2*i}","15K",{1:f"Net-(Q{q2+1}-E)",2:"-12V"})
        expect(f"R{20+i}","10K",{1:inv,2:fold2});expect(f"R{22+i}","200K",{1:opout,2:inv})
        expect(f"R{24+i}","1K",{1:outcap,2:opout});expect(f"C{8+i}","10U",{1:outcap,2:f"OUT-{i}"})
        expect(f"R{28+i}","100K",{1:f"OUT-{i}",2:"GND"})
        channels.append({"channel":i,"first_pair":[q1,q1+1],"second_pair":[q2,q2+1],
                         "first_input_gain_ideal":1.18,"interstage_inverting_ideal_gain":-12,"second_output_inverting_ideal_gain":-20})
    for i,j in enumerate((5,6,7,8)):
        p=(5+5*i);expect(f"J{j}","PJ398",{"S":"GND","T":f"Net-(J10-J{j}_1)","TN":f"Net-(J10-J{j}_2)"})
        if contacts["J10"][str(p)]!=contacts[f"J{j}"]["T"]or contacts["J10"][str(p-1)]!=contacts[f"J{j}"]["TN"]:
            raise ValueError("Original front jack header differs")
    if any(functions["J10",str(i)]!=functions["J11",str(i)]for i in range(1,25)):raise ValueError("Original front/back same-number names differ")
    for pin,net in ((4,"GND"),(5,"IN-1"),(10,"OUT-1"),(14,"OUT-1"),(15,"IN-2"),(20,"OUT-2")):
        if contacts["J11"][str(pin)]!=net:raise ValueError("Original normalled rear routing differs")
    return {"scope":"original_historical_v1_full_literal_contact_ledger_and_conditional_panel_normal","coverage":cov,
            "ledger":[{"ref":k,"value":p.findtext("value"),"manufacturer_part":mpn(k),"contacts":contacts[k]}for k,p in parts.items()],
            "two_stage_channel_topology":channels,"conditional_J5_input_normal_ground":True,
            "conditional_J7_input_normal_OUT1":True,"conditional_same_number_header_mating":True,
            "actual_physical_normal_contacts_verified":False,"actual_transistor_model_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

def measure(directory):
    files=pinned(directory);xml=export_xml(files);r=review(xml)
    bom={ref:x for x in csv.DictReader(io.StringIO(files["Wavefolder-BOM.csv"].decode()))for ref in x["Ref"].split()}
    if any(bom[k]["Value2"]!="LIN"or bom[k]["Value"]!="100K"for k in("RV6","RV8")):raise ValueError("Original input attenuator BOM differs")
    r["input_pot_BOM_taper"]="LIN";neg=[]
    for label,ref,pin,target in (("wrong_normal","J11","14","GND"),("wrong_BJT_base","Q1","2","GND"),("wrong_first_feedback","R3","2","GND"),("wrong_output_cap","C9","2","GND")):
        z=ET.fromstring(xml);nets=z.findall("nets/net");dst=next(n for n in nets if n.get("name")==target)
        old,p=next((n,p)for n in nets for p in n.findall("node")if (p.get("ref"),p.get("pin"))==(ref,pin));old.remove(p);dst.append(p)
        try:review(ET.tostring(z))
        except ValueError as e:neg.append({"control":label,"refused":True,"reason":str(e)})
        else:raise ValueError("Original topology mutation escaped")
    r["negative_controls"]=neg;return r

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory),sort_keys=True,separators=(",",":"),allow_nan=False))
