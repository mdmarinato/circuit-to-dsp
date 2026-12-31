"""Original Filter2 literal state-variable filter, pot and switch contact review."""
import argparse,json
from pathlib import Path
import sys
from xml.etree import ElementTree as ET
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_filter2_intake import pinned,export_xml
from scripts.check_len_mixer1_intake import review_xml
from scripts.check_len_mixer2_intake import pinless_inventory
from circuit2vult.kicad import parse_kicad_xml
from circuit2dsp.native_hierarchy_source import _parse_native,_literal
from circuit2dsp.native_pcb_pair import _children,_field
JACKS={"J101":{"S":"GND","T":"IN-1","TN":"unconnected-(J101-PadTN)"},"J102":{"S":"GND","T":"OUT-1","TN":"unconnected-(J102-PadTN)"},
       "J103":{"S":"GND","T":"IN-2","TN":"IN-1"},"J104":{"S":"GND","T":"OUT-2","TN":"unconnected-(J104-PadTN)"}}
U1={"4":"+12V","11":"-12V","1":"Net-(C5-Pad2)","7":"Net-(C10-Pad2)","3":"Net-(U1A-+)","2":"Net-(U1A--)","5":"Net-(U1B-+)","6":"Net-(U1B--)","10":"Net-(U1C-+)","8":"Net-(U1C--)","9":"Net-(U1C--)","12":"Net-(U1D-+)","13":"Net-(U1D--)","14":"Net-(U1D--)"}
PINLESS={"A101":(True,False),"H101":(True,False),"H102":(False,True),"H103":(True,False),"H104":(False,True),"H105":(True,False)}
def review(xml):
    coverage=review_xml(xml);root=parse_kicad_xml(xml)
    if (coverage["components"],coverage["nets"],coverage["contacts"],coverage["declared_unit_contacts"])!=(76,56,238,238) or coverage["declared_missing_from_xml"] or coverage["observed_without_unit_declaration"]:
        raise ValueError("Exact literal coverage differs.")
    parts={v.get("ref"):v for v in root.findall("components/comp")};contacts={ref:{} for ref in parts}
    for net in root.findall("nets/net"):
        for n in net.findall("node"):contacts[n.get("ref")][n.get("pin")]=net.get("name")
    pinless=pinless_inventory(xml)
    if {v["reference"]:(v["exclude_from_board"],v["exclude_from_bom"]) for v in pinless}!=PINLESS:
        raise ValueError("Exact mechanical/pinless declarations differ.")
    for ref,p in parts.items():
        ns=[v.get("num") for v in p.findall("units/unit/pins/pin")]
        if len(ns)!=len(set(ns)) or (not ns)!=(ref in PINLESS):raise ValueError("Unexpected repeated/missing unit declaration.")
    def fields(ref):return {v.get("name"):v.text for v in parts[ref].findall("fields/field")}
    if contacts["U1"]!=U1 or fields("U1").get("ManufacturerPartNum")!="TL074BCN":raise ValueError("Original input/output amp pins differ.")
    for ref,v in JACKS.items():
        if contacts[ref]!=v:raise ValueError("Literal jack contact differs.")
    channels=[]
    for c,offset,capoff,u,frontin,frontout,pot in ((1,0,0,"U2","D","A",1),(2,16,5,"U3","C","B",4)):
        R=lambda n:f"R{n+offset}";C=lambda n:f"C{n+capoff}";G=f"RV{pot}";Q=f"RV{pot+1}";F=f"RV{pot+2}"
        hp,bp,lp=(f"HP-{c}",f"BP-{c}",f"LP-{c}");q=f"Q-CTRL-{c}";fin=f"FILTER-IN-{c}"
        r4=f"Net-({R(4)}-Pad2)";r6=f"Net-({R(6)}-Pad1)";r10=f"Net-({R(10)}-Pad1)";r12=f"Net-({R(12)}-Pad1)"
        f1,f2=f"F-CTRL-{c}-1",f"F-CTRL-{c}-2";amin=f"Net-({u}A--)";bmin=f"Net-({u}B--)";cmin=f"Net-({u}C--)";dmin=f"Net-({u}D--)"
        op={"4":"+12V","11":"-12V","8":bp,"10":"GND","12":"GND","3":"GND","7":hp,"14":lp,"1":r4,"2":amin,"6":bmin,"9":cmin,"13":dmin,"5":q}
        if contacts[u]!=op or fields(u).get("ManufacturerPartNum")!="TL074BCN":raise ValueError("Exact state-variable amp contacts differ.")
        gain={"1":"GND","2":fin,"3":f"Net-(U1{frontin}--)","4":"GND","5":f"Net-({C(4)}-Pad1)","6":f"Net-({G}-Pad6)"}
        qpot={"1":"GND","2":"GND","3":r6};freq={"1":r12,"2":f2,"3":bp,"4":r10,"5":f1,"6":hp}
        for ref,value,expected,manufacturer in ((G,"50K",gain,"RD902F-*"),(Q,"50K",qpot,"RD901F-*"),(F,"10K",freq,"RD902F-*")):
            if contacts[ref]!=expected or parts[ref].findtext("value")!=value or fields(ref).get("ManufacturerPartNum")!=manufacturer or fields(ref).get("Value2")!="LOG":raise ValueError("Original pot contact/label differs.")
        sw=f"SW{c}";expected={"1":lp,"2":f"Net-({G}-Pad6)","3":f"unconnected-({sw}-Pad3)","4":bp,"6":hp}
        if contacts[sw]!=expected or fields(sw).get("ManufacturerPartNum")!="A24JP" or fields(sw).get("Note")!="Pins 3 & 5 must be connected":raise ValueError("Original switch contact/note differs.")
        passive={R(1):("1M",f"IN-{c}","GND"),R(2):("100K",f"Net-(U1{frontin}-+)","GND"),
          R(3):("10K",fin,amin),R(4):("22K",amin,r4),R(5):("22K",r4,q),R(6):("1K",r6,q),R(7):("10K",q,bp),
          R(8):("15K",bmin,lp),R(9):("15K",bmin,hp),R(10):("68R",r10,"GND"),R(11):("10K",f1,cmin),
          R(12):("68R",r12,"GND"),R(13):("10K",f2,dmin),R(14):("1M",f"Net-(U1{frontout}-+)","GND"),
          R(15):("100K",f"Net-(U1{frontout}--)",f"OUT-{c}"),R(16):("51R",f"Net-({C(5)}-Pad2)",f"OUT-{c}"),
          C(1):("1U",f"IN-{c}",f"Net-(U1{frontin}-+)"),C(2):("2N2",cmin,bp),C(3):("2N2",dmin,lp),
          C(4):("1U",f"Net-({C(4)}-Pad1)",f"Net-(U1{frontout}-+)"),C(5):("22P",f"Net-(U1{frontout}--)",f"Net-({C(5)}-Pad2)")}
        for ref,(value,a,b) in passive.items():
            if parts[ref].findtext("value")!=value or contacts[ref]!={"1":a,"2":b}:raise ValueError("Exact signal component differs: "+ref)
        channels.append({"channel":c,"amp":u,"gain_dual_pot":G,"Q_rheostat":Q,"frequency_dual_pot":F,"switch":sw,"high_pass":hp,"band_pass":bp,"low_pass":lp})
    for a,b in (("J105","J106"),("J107","J108")):
        if contacts[a]!=contacts[b]:raise ValueError("Mating contacts differ.")
    for i in range(101,109):
        ref=f"C{i}";expected={"1":"+12V","2":"GND"} if i%2 else {"1":"GND","2":"-12V"}
        if contacts[ref]!=expected or parts[ref].findtext("value")!=("10U" if i<103 else "100N"):raise ValueError("Original rail capacitor differs.")
    ledger=[{"ref":ref,"value":p.findtext("value"),"manufacturer_part":fields(ref).get("ManufacturerPartNum"),"contacts":contacts[ref]} for ref,p in parts.items()]
    return {"scope":"pinned_Filter2_literal_unique_contact_ledger_only","coverage":coverage,"ledger":ledger,"channels":channels,
            "pinless_components":pinless,"input_normal":"J103.TN -> IN-1","mating_pin_pairs":17,
            "switch_bridge_literal_note":"Pins 3 & 5 must be connected","strict_hierarchy_refusal_retained":"Missing or duplicate declared unit pins.",
            "source_certified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
def controls(xml):
    rows=[]
    for label,ref,pin,dest in (("wrong_input_normal","J103","TN","GND"),("gain_wiper","RV1","2","GND"),("frequency_wiper","RV3","5","GND"),
      ("Q_rheostat","RV2","3","GND"),("wrong_integrator_feedback","C2","2","GND"),("mode_switch_common","SW1","2","GND"),("mating_connector","J106","4","GND")):
        root=ET.fromstring(xml);nets=root.findall("nets/net");to,=[n for n in nets if n.get("name")==dest]
        (old,node),=[(n,p) for n in nets for p in n.findall("node") if (p.get("ref"),p.get("pin"))==(ref,pin)]
        old.remove(node);to.append(node)
        try:review(ET.tostring(root))
        except ValueError as e:rows.append({"control":label,"refused":True,"reason":str(e)})
        else:raise ValueError("Changed contact unexpectedly accepted.")
    return rows
def mechanical(board):
    r=_parse_native(board,"kicad_pcb");out=[]
    for f in _children(r,"footprint"):
        ref=_field(f,"Reference")
        if ref not in ("H102","H104"):continue
        pads=_children(f,"pad")
        if len(pads)!=1 or _literal(pads[0][1])!="" or pads[0][2]!="np_thru_hole" or _children(pads[0],"net"):raise ValueError("Actual original mounting pad declaration differs.")
        out.append({"ref":ref,"pad_type":"np_thru_hole","number":None,"net":None})
    if len(out)!=2:raise ValueError("Mounting hole population differs.")
    return sorted(out,key=lambda x:x["ref"])
def measure(directory):
    files=pinned(directory);xml,diag=export_xml(files)
    if diag:raise ValueError("Unexpected original CAD message.")
    out=review(xml);out["negative_controls"]=controls(xml);out["selected_nonplated_mounting_pad_review"]=mechanical(files["Filter2.kicad_pcb"]);return out
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory),indent=2,allow_nan=False))
