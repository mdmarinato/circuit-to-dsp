"""Exact four-channel Switches signal/control/power contact review."""
import argparse,json
from pathlib import Path
import sys
from xml.etree import ElementTree as ET
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_switches_intake import pinned,export_xml
from scripts.check_len_mixer1_intake import review_xml,anonymous_pads
from scripts.check_len_mixer2_intake import pinless_inventory
from circuit2vult.kicad import parse_kicad_xml
PINLESS={"A1":(True,False),**{f"H{i}":(i not in (2,4,7,9),i in (2,4,7,9)) for i in range(1,11)}}
def review(xml):
    coverage=review_xml(xml);root=parse_kicad_xml(xml)
    if (coverage["components"],coverage["nets"],coverage["contacts"],coverage["declared_unit_contacts"])!=(109,72,326,326) or coverage["declared_missing_from_xml"] or coverage["observed_without_unit_declaration"]:
        raise ValueError("Exact literal coverage differs.")
    parts={v.get("ref"):v for v in root.findall("components/comp")};contacts={ref:{} for ref in parts}
    for net in root.findall("nets/net"):
        for n in net.findall("node"):contacts[n.get("ref")][n.get("pin")]=net.get("name")
    pinless=pinless_inventory(xml)
    if {v["reference"]:(v["exclude_from_board"],v["exclude_from_bom"]) for v in pinless}!=PINLESS:raise ValueError("Pinless declarations differ.")
    for ref,p in parts.items():
        ns=[v.get("num") for v in p.findall("units/unit/pins/pin")]
        if len(ns)!=len(set(ns)) or (not ns)!=(ref in PINLESS):raise ValueError("Unexpected repeated/missing unit declaration.")
    def mfr(ref):return {v.get("name"):v.text for v in parts[ref].findall("fields/field")}.get("ManufacturerPartNum")
    def exact(ref,value,nets,manufacturer=None):
        if parts[ref].findtext("value")!=value or contacts[ref]!=nets or (manufacturer is not None and mfr(ref)!=manufacturer):
            raise ValueError("Original contact/value differs: "+ref)
    channels=[]
    for group,amp,logic in ((0,"U1","U2"),(1,"U3","U4")):
        off=22*group;qo=6*group;co=4*group
        first=2*group+1
        op={"4":"+12V","11":"-12V"};ff={"1":"+5V","13":"+5V","14":"+5V","7":"GND"}
        for i in (0,1):
            c=first+i;R=lambda n:f"R{n+off+i}";Q=lambda n:f"Q{n+qo+i}";C=lambda n:f"C{n+co+i}"
            d1=f"Net-({Q(3)}-D)";d2=f"Net-({Q(5)}-D)";b=f"Net-({Q(1)}-B)";col=f"Net-({Q(1)}-C)"
            l=f"{logic}{'AB'[i]}";u=f"{amp}{'BC'[i]}";clk=f"Net-({l}-C)";data=f"Net-({l}-D)";lq=f"Net-({l}-Q)";pre=f"Net-({l}-~{{S}})"
            inp,out,mute,sw,led=(f"{name}-{c}" for name in ("IN","OUT","MUTE","SWITCH","LED"))
            normal="GND" if c==1 else f"IN-{c-1}"
            exact(f"J{2*c-1}","WQP-PJ398",{"S":"GND","T":inp,"TN":normal})
            exact(f"J{2*c}","WQP-PJ398",{"S":"GND","T":out,"TN":f"unconnected-(J{2*c}-PadTN)"})
            exact(Q(1),"2N3906",{"1":"+5V","2":b,"3":col},"2N3906TAR")
            for n,dr in ((3,d1),(5,d2)):exact(Q(n),"J109",{"1":dr,"2":"GND","3":mute},"J109-D26Z")
            for n,val,a,z in ((1,"10K",sw,"GND"),(3,"10K","+5V",pre),(5,"1K",sw,clk),(7,"330R",lq,led),
                (9,"100k","GND",inp),(11,"10K",lq,b),(13,"10K",col,"-12V"),(15,"240K",col,mute),
                (17,"10K",f"Net-({u}--)",d1),(19,"10K",d1,d2),(21,"1K",f"Net-({R(21)}-Pad1)",out)):
                exact(R(n),val,{"1":a,"2":z})
            exact(C(1),"100N",{"1":pre,"2":"GND"});exact(C(3),"100N",{"1":mute,"2":"GND"})
            exact(f"SW{c}","D6RLxxF1",{"1":"+5V","2":"+5V","6":"GND","5":led,"3":sw,"4":sw},"D6RLBUF1 LFS")
            if i==0:
                op.update({"5":inp,"6":f"Net-({u}--)","7":f"Net-({u}--)","3":d2,"2":out,"1":f"Net-({R(21)}-Pad1)"})
                ff.update({"3":clk,"2":data,"6":data,"5":lq,"4":pre})
            else:
                op.update({"10":inp,"8":f"Net-({u}--)","9":f"Net-({u}--)","12":d2,"13":out,"14":f"Net-({R(21)}-Pad1)"})
                ff.update({"11":clk,"12":data,"8":data,"9":lq,"10":pre})
            channels.append({"channel":c,"input_normal":normal,"input_buffer":u,"output_buffer":f"{amp}{'AD'[i]}",
                "logic_unit":l,"PNP":Q(1),"JFETs":[Q(3),Q(5)],"mute_RC":[R(15),C(3)],"shunt_resistance_ohm":10000})
        exact(amp,"TL074",op,"TL074BCN");exact(logic,"SN74HCS74",ff,"SN74HCS74DR")
    for a,b in (("J10","J12"),("J11","J13")):
        if len(contacts[a])!=10 or contacts[a]!=contacts[b]:raise ValueError("Mating contacts differ.")
    for i,c in ((11,1),(12,2),(19,3),(20,4)):exact(f"C{i}","1N",{"1":"+5V","2":f"SWITCH-{c}"})
    exact("J9","Conn_Eurorack_16",{str(i):("-12V" if i<=2 else "GND" if i<=8 else "+12V" if i<=10 else "+5V" if i<=12 else {13:"unconnected-(J9-CV-Pad13)",14:"unconnected-(J9-Pad14)",15:"unconnected-(J9-GATE-Pad15)",16:"unconnected-(J9-Pad16)"}[i]) for i in range(1,17)})
    ledger=[{"ref":ref,"value":p.findtext("value"),"manufacturer_part":mfr(ref),"contacts":contacts[ref]} for ref,p in parts.items()]
    return {"scope":"pinned_Switches_literal_contact_ledger_only","coverage":coverage,"ledger":ledger,"channels":channels,
        "pinless_components":pinless,"mating_pin_pairs":20,"strict_hierarchy_refusal_retained":"Missing or duplicate declared unit pins.",
        "source_certified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
def controls(xml):
    rows=[]
    for label,ref,pin in (("normal","J3","TN"),("JFET_gate","Q3","3"),("JFET_drain","Q5","1"),("logic_feedback","U2","6"),("mute_RC","R15","2"),("output_feedback","U1","2"),("button","SW1","3"),("mating","J12","8")):
        root=ET.fromstring(xml);nets=root.findall("nets/net");to,=[n for n in nets if n.get("name")=="GND"]
        (old,node),=[(n,p) for n in nets for p in n.findall("node") if (p.get("ref"),p.get("pin"))==(ref,pin)]
        old.remove(node);to.append(node)
        try:review(ET.tostring(root))
        except ValueError as e:rows.append({"control":label,"refused":True,"reason":str(e)})
        else:raise ValueError("Changed contact unexpectedly accepted.")
    return rows
def measure(directory):
    f=pinned(directory);xml,diag=export_xml(f)
    if diag:raise ValueError("Unexpected CAD diagnostic.")
    r=review(xml);r["negative_controls"]=controls(xml)
    pads=anonymous_pads(f["Switches.kicad_pcb"])
    if {(p["reference"],p["type"],p["net_declaration"]) for p in pads}!={(f"H{i}","np_thru_hole",False) for i in (2,4,7,9)}:raise ValueError("Exact anonymous mechanical pad declarations differ.")
    r["nonplated_mounting_pad_review"]=pads
    return r
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory),indent=2,allow_nan=False))
