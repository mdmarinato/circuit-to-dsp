"""Literal two-channel LFO component/contact ledger, not oscillator certification."""
import argparse,json
from pathlib import Path
import sys
from xml.etree import ElementTree as ET
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_lfo_analog_intake import pinned,export_xml
from scripts.check_len_mixer1_intake import review_xml
from scripts.check_len_mixer2_intake import pinless_inventory


def review(xml):
    coverage=review_xml(xml)
    if (coverage["components"],coverage["nets"],coverage["contacts"],coverage["declared_unit_contacts"])!=(80,51,234,234) or coverage["declared_missing_from_xml"] or coverage["observed_without_unit_declaration"]:
        raise ValueError("Exact literal coverage differs.")
    root=ET.fromstring(xml)
    parts={v.get("ref"):v for v in root.findall("components/comp")}
    contacts={ref:{} for ref in parts}
    for net in root.findall("nets/net"):
        for n in net.findall("node"):contacts[n.get("ref")][n.get("pin")]=net.get("name")
    checked=set()
    def fields(ref):return {f.get("name"):f.text for f in parts[ref].findall("fields/field")}
    def expect(ref,value,pins,manufacturer=None):
        if ref not in parts or parts[ref].findtext("value")!=value or contacts[ref]!=pins or (manufacturer is not None and fields(ref).get("ManufacturerPartNum")!=manufacturer):
            raise ValueError("Exact original value/contact differs: "+ref)
        checked.add(ref)
    def passive(ref,v,a,b):expect(ref,v,{"1":a,"2":b})
    channels=[]
    for c,ro,co,qo,rv,rate_pot,jo in ((1,0,0,0,"RV1","RV3",0),(2,20,4,2,"RV2","RV4",2)):
        R=lambda i:f"R{i+ro}";C=lambda i:f"C{i+co}";Q=lambda i:f"Q{i+qo}"
        U=f"U{c}"; feedback=f"FEEDBACK-{c}"; range_net=f"RANGE-{c}";rate=f"RATE-{c}"
        hi=f"RANGE-HI-{c}";lo=f"RANGE-LO-{c}";sq=f"OUT-SQUARE-{c}";sine=f"OUT-SINE-{c}";led=f"LED-{c}"
        uap=f"Net-({U}A-+)";ubm=f"Net-({U}B--)";udp=f"Net-({U}D-+)";udm=f"Net-({U}D--)"
        q1b,q1c,q1e=(f"Net-({Q(1)}-{k})" for k in ("B","C","E"))
        q2b,q2c,q2e=(f"Net-({Q(2)}-{k})" for k in ("B","C","E"))
        raw=f"Net-({C(4)}-Pad2)";trim=f"Net-({R(11)}-Pad1)"
        expect(U,"TL074",{"1":feedback,"2":"GND","3":uap,"4":"+12V","5":"GND","6":ubm,
            "7":range_net,"8":raw,"9":q1c,"10":q2c,"11":"-12V","12":udp,"13":udm,"14":led},"TL074BCN")
        for ref,b,cl,e in ((Q(1),q1b,q1c,q1e),(Q(2),q2b,q2c,q2e)):
            expect(ref,"2N3904",{"1":e,"2":b,"3":cl},"2N3904 PBFREE")
        expect(rv,"25K",{"1":q2e,"2":trim,"3":q1e},"PV36W253C01B00")
        for ref,v,a,b in (
            (C(1),"10N",ubm,hi),(C(2),"470N",ubm,lo),(C(3),"47P",uap,feedback),(C(4),"3N3",q1c,raw),
            (R(1),"300K",rate,ubm),(R(2),"100K",range_net,uap),(R(3),"4M7","+12V",uap),
            (R(4),"200K",uap,feedback),(R(5),"11K",feedback,sq),(R(6),"10K",sq,"GND"),
            (R(7),"100K",q1b,range_net),(R(8),"2K2","GND",q1b),(R(9),"10K","+12V",q1c),
            (R(10),"220R",q1e,q2e),(R(11),"68K",trim,"-12V"),(R(12),"10K","+12V",q2c),
            (R(13),"470R",q2b,"GND"),(R(14),"36K",q2c,"GND"),(R(15),"36K",q1c,raw),
            (R(16),"51R",raw,sine),(R(17),"220K",raw,udm),(R(18),"220K","+12V",udp),
            (R(19),"36K",udp,"GND"),(R(20),"100K",led,udm)):
            passive(ref,v,a,b)
        floor=f"R{41+2*(c-1)}";floor_net=f"Net-({floor}-Pad1)";led_r=f"R{42+2*(c-1)}"
        expect(rate_pot,"100K",{"1":floor_net,"2":rate,"3":feedback},"RD901F-*")
        passive(floor,"220R",floor_net,"GND")
        expect(f"SW{c}","SPDT_ON_ON",{"1":hi,"2":range_net,"3":lo},"10TC410")
        expect(f"D{c}","LED_3mm_Blue",{"1":f"Net-(D{c}-K)","2":led},"WP710A10QBD/D")
        passive(led_r,"1K",f"Net-(D{c}-K)","GND")
        for j,n in ((f"J{1+jo}",sq),(f"J{2+jo}",sine)):
            expect(j,"WQP-PJ398",{"S":"GND","T":n,"TN":f"unconnected-({j}-PadTN)"})
        channels.append({"channel":c,"opamp":U,"range_switch":f"SW{c}","rate_pot":rate_pot,
            "shape_trim":rv,"timing_capacitors":[C(1),C(2)],"transistors":[Q(1),Q(2)],
            "square_output":sq,"sine_output":sine,"selector_common":range_net})
    for i in range(9,15):
        ref=f"C{i}"
        if i%2:passive(ref,"10U" if i<11 else "100N","+12V","GND")
        else:passive(ref,"10U" if i<11 else "100N","GND","-12V")
    expect("J5","Conn_Eurorack_10",{str(i):"-12V" if i<3 else "+12V" if i>8 else "GND" for i in range(1,11)})
    names=("RATE","FEEDBACK","RANGE-HI","RANGE-LO","RANGE","LED","OUT-SQUARE","OUT-SINE")
    mating={str(i+1+8*(c-1)):f"{n}-{c}" for c in (1,2) for i,n in enumerate(names)};mating["17"]="GND"
    expect("J6","Conn_Front",mating)
    expect("J7","Conn_Back",mating)
    expect("A1","Cable_Eurorack_10",{})
    if set(parts)!=checked or len(checked)!=80 or {v["reference"] for v in pinless_inventory(xml)}!={"A1"}:
        raise ValueError("Literal component population differs.")
    ledger=[{"ref":ref,"value":p.findtext("value"),"manufacturer_part":fields(ref).get("ManufacturerPartNum"),
             "contacts":contacts[ref]} for ref,p in parts.items()]
    return {"scope":"original_Dual_Analog_LFO_literal_contact_ledger_only","coverage":coverage,"ledger":ledger,
            "channels":channels,"mating_contact_pairs":17,"source_certified":False,
            "oscillation_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


def controls(xml):
    rows=[]
    for label,ref,pin,target in (("wrong_cap_range","C1","2","RANGE-LO-1"),
        ("wrong_rate_wiper","RV3","2","GND"),("wrong_switch_common","SW2","2","GND"),
        ("transistor_base","Q1","2","GND"),("wrong_sine_feedback","U1","9","GND"),
        ("mating_contact","J7","1","GND"),("jack_normal","J1","TN","GND")):
        root=ET.fromstring(xml);nets=root.findall("nets/net");dest,=[n for n in nets if n.get("name")==target]
        old,node=next((n,p) for n in nets for p in n.findall("node") if (p.get("ref"),p.get("pin"))==(ref,pin))
        old.remove(node);dest.append(node)
        try:review(ET.tostring(root))
        except ValueError as e:rows.append({"control":label,"refused":True,"reason":str(e)})
        else:raise ValueError("Changed contact unexpectedly accepted.")
    return rows


def measure(directory):
    xml,diagnostic=export_xml(pinned(directory))
    r=review(xml);r["negative_controls"]=controls(xml);return r


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory),indent=2,allow_nan=False))
