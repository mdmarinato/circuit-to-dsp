"""Exact original FX literal electrical contact ledger and unresolved boundaries."""
import argparse,csv,io,json,sys
from pathlib import Path
from xml.etree import ElementTree as ET
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_fx_intake import pinned,export_xml,review_xml
from scripts.check_len_mixer2_intake import pinless_inventory

ABE={1:"ABE-VPOT",2:"ABE-CTL5",3:"ABE-CTL4",4:"ABE-CTL3",5:"ABE-CTL2",6:"ABE-CTL1",
     7:"ABE-OUT2-",8:"ABE-OUT2+",9:"ABE-OUT1+",10:"ABE-OUT1-",11:"ABE-IN",12:"GND",13:"+8V"}

def review(xml):
    cov=review_xml(xml)
    if (cov["components"],cov["nets"],cov["contacts"],cov["declared_unit_contacts"])!=(66,42,206,206)or cov["declared_missing_from_xml"]or cov["observed_without_unit_declaration"]:
        raise ValueError("Original FX declared contacts differ")
    root=ET.fromstring(xml);parts={p.get("ref"):p for p in root.findall("components/comp")};contacts={k:{}for k in parts}
    for net in root.findall("nets/net"):
        for n in net.findall("node"):contacts[n.get("ref")][n.get("pin")]=net.get("name")
    def mpn(k):return next((v.text for v in parts[k].findall("fields/field")if v.get("name")=="ManufacturerPartNum"),None)
    def expect(k,val,pins,code=None):
        if parts[k].findtext("value")!=val or contacts[k]!={str(i):n for i,n in pins.items()}or(code is not None and mpn(k)!=code):
            raise ValueError("Original critical contact/value differs: "+k)
    expect("A1","ABE-01",ABE,"ABE-01");expect("J9","Conn_01x13",ABE)
    expect("U1","LM7808_TO220",{1:"+12V",2:"GND",3:"+8V"},"MC7805ACTG")
    expect("U2","TL072",{1:"Net-(U2A--)",2:"Net-(U2A--)",3:"Net-(U2A-+)",4:"-12V",5:"GND",
        6:"Net-(U2B--)",7:"Net-(U2A-+)",8:"+12V"},"TL072BCP")
    expect("U3","TL074",{1:"MIX-IN-WET-1",2:"Net-(U3A--)",3:"Net-(U3A-+)",4:"+12V",5:"GND",
        6:"Net-(U3B--)",7:"Net-(C15-Pad2)",8:"Net-(C16-Pad2)",9:"Net-(U3C--)",10:"GND",11:"-12V",
        12:"Net-(U3D-+)",13:"Net-(U3D--)",14:"MIX-IN-WET-2"},"TL074BCN")
    for ref,val,pins in (
      ("R5","20K",{1:"Net-(U2B--)",2:"Net-(U2A-+)"}),("R6","100K",{1:"AUDIO-IN",2:"Net-(U2B--)"}),
      ("C8","5P6",{1:"Net-(U2B--)",2:"Net-(U2A-+)"}),("C9","10U",{1:"Net-(U2A-+)",2:"ABE-IN"}),
      ("C10","10U",{1:"Net-(U2A--)",2:"MIX-IN-DRY"}),("C7","100N",{1:"+8V",2:"GND"}),
      ("R1","4K7",{1:"Net-(R1-Pad1)",2:"ABE-CTL1"}),("R2","47K",{1:"Net-(R2-Pad1)",2:"ABE-CTL1"}),
      ("R3","47K",{1:"ABE-CTL1",2:"GND"}),("R4","1K",{1:"Net-(D1-A)",2:"ABE-CTL5"}),
      ("D1","1N4148",{1:"Net-(D1-K)",2:"Net-(D1-A)"}),
      ("SW1","SW_SPDT",{1:"Net-(R1-Pad1)",2:"ABE-VPOT",3:"Net-(R2-Pad1)"}),
      ("SW2","SW_Push_LED",{1:"Net-(D1-K)",2:"Net-(D1-K)",3:"GND",4:"GND",5:"Net-(D1-K)",6:"GND"}),
      ("RV4","100K",{1:"MIX-IN-DRY",2:"MIX-OUT-2",3:"MIX-IN-WET-2",4:"MIX-IN-DRY",5:"MIX-OUT-1",6:"MIX-IN-WET-1"})):
        expect(ref,val,pins)
    channels=[]
    for i,unit in enumerate(("A","D"),1):
        plus,minus=f"ABE-OUT{i}+",f"ABE-OUT{i}-";wet=f"MIX-IN-WET-{i}"
        ampplus=f"Net-(U3{unit}-+)";ampminus=f"Net-(U3{unit}--)"
        expect(f"R{5+2*i}","10K",{1:plus,2:ampplus});expect(f"R{6+2*i}","10K",{1:minus,2:ampminus})
        expect(f"R{9+2*i}","2K2",{1:plus,2:"GND"});expect(f"R{10+2*i}","2K2",{1:minus,2:wet})
        expect(f"C{9+2*i}","470P",{1:ampplus,2:"GND"});expect(f"C{10+2*i}","470P",{1:ampminus,2:wet})
        mix=f"MIX-OUT-{i}";inv=f"Net-(U3{('B','C')[i-1]}--)";out=f"Net-(C{14+i}-Pad2)";capport=f"Net-(C{16+i}-Pad2)"
        expect(f"R{14+i}","20K",{1:mix,2:inv});expect(f"R{16+i}","100K",{1:inv,2:out});expect(f"C{14+i}","5P6",{1:inv,2:out})
        expect(f"C{16+i}","10U",{1:out,2:capport});expect(f"R{18+i}","100K",{1:capport,2:"GND"});expect(f"R{20+i}","270R",{1:capport,2:f"OUT-{i}"})
        channels.append({"channel":i,"wet_positive_shunt_on_external_port":f"R{9+2*i}",
                         "wet_feedback_resistor_to_external_negative_port":f"R{10+2*i}",
                         "wet_direct_feedback_capacitor":f"C{10+2*i}","wet_external_minus_output_impedance_required_for_DC_feedback":True})
    for i in range(1,4):
        expect(f"RV{i}","100K",{1:"GND",2:f"ABE-CTL{5-i}",3:"ABE-VPOT"})
    for r,tip,normal in (("J1","AUDIO-IN","GND"),("J2","OUT-1","unconnected-(J2-PadTN)"),("J3","OUT-2","unconnected-(J3-PadTN)")):
        expect(r,"WQP-PJ398",{"T":tip,"TN":normal,"S":"GND"})
    if contacts["J4"]!=contacts["J6"]or len(contacts["J4"])!=9 or contacts["J5"]!=contacts["J7"]or len(contacts["J5"])!=6:
        raise ValueError("Original front/back mating declaration differs")
    return {"scope":"original_FX_literal_contact_ledger_and_external_ABE_dependency","coverage":cov,"ledger":[{"ref":k,"value":p.findtext("value"),"manufacturer_part":mpn(k),"contacts":contacts[k]}for k,p in parts.items()],
            "wet_channel_topology":channels,"nominal_supply_symbol":"LM7808_TO220","supply_MPN":"MC7805ACTG","external_supply_net":"+8V",
            "actual_ABE_output_impedance_verified":False,"direct_resistive_DC_feedback_if_external_minus_is_ideal_forced_source":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

def measure(directory):
    files=pinned(directory);xml,_=export_xml(files);r=review(xml)
    bom={ref:row for row in csv.DictReader(io.StringIO(files["FX-BOM.csv"].decode()))for ref in row["Ref"].split()}
    if bom["U1"]["Value"]!="LM7808_TO220"or bom["U1"]["ManuPartNum"]!="MC7805ACTG"or bom["RV4"]["Value2"]!="LIN":
        raise ValueError("Original regulator or mix pot BOM differs")
    r["original_BOM_supply_symbol"]=bom["U1"]["Value"];r["original_BOM_supply_MPN"]=bom["U1"]["ManuPartNum"]
    r["original_BOM_supply_description"]=bom["U1"]["Description"];r["mix_pot_taper"]="LIN"
    controls=[]
    for name,ref,pin,target in (("invented_wet_feedback","R12","1","Net-(U3A--)"),("invented_positive_ground_resistor","R11","1","Net-(U3A-+)"),
                              ("different_socket_pin","J9","13","GND"),("wrong_jack_input_normal","J1","TN","+12V")):
        x=ET.fromstring(xml);nets=x.findall("nets/net");dst=next(n for n in nets if n.get("name")==target)
        old,node=next((n,p)for n in nets for p in n.findall("node")if (p.get("ref"),p.get("pin"))==(ref,pin))
        old.remove(node);dst.append(node)
        try:review(ET.tostring(x))
        except ValueError as e:controls.append({"control":name,"refused":True,"reason":str(e)})
        else:raise ValueError("Wrong original contact control accepted")
    r["negative_controls"]=controls
    return r

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory),sort_keys=True,separators=(",",":"),allow_nan=False))
