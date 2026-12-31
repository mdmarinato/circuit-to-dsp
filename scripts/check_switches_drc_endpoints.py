"""Attribute original DRC endpoint net labels to exact mating connector declarations."""
import argparse,json,os,re,subprocess,sys
from pathlib import Path
from tempfile import TemporaryDirectory
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_switches_intake import pinned,export_xml
from scripts.check_len_switches_topology import review
from scripts.check_native_board_drc import summarize_drc
from circuit2dsp.native_hierarchy_source import _parse_native,_literal
from circuit2dsp.native_pcb_pair import _children,_field

def uuid(token):
    v=_literal(token) if token.startswith('"') else token
    if not re.fullmatch(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}",v):
        raise ValueError("Invalid board UUID.")
    return v

def measure(directory):
    files=pinned(directory);xml,diag=export_xml(files)
    if diag:raise ValueError("Unexpected CAD diagnostic.")
    topo=review(xml);parts={v["ref"]:v["contacts"] for v in topo["ledger"]}
    mating={}
    for a,b in (("J10","J12"),("J11","J13")):
        for pin,net in parts[a].items():
            if parts[b].get(pin)!=net:raise ValueError("Exact mating contact differs.")
            mating.setdefault(net,[]).append([f"{a}.{pin}",f"{b}.{pin}"])
    with TemporaryDirectory() as tmp:
        p=Path(tmp)
        for n,b in files.items():(p/n).write_bytes(b)
        env=dict(os.environ)
        for k in ("XDG_CACHE_HOME","XDG_CONFIG_HOME","XDG_DATA_HOME"):
            q=p/k;q.mkdir();env[k]=str(q)
        proc=subprocess.run(["kicad-cli","pcb","drc","--format","json","--severity-all","--schematic-parity","--exit-code-violations","-o","drc.json","Switches.kicad_pcb"],
                            cwd=p,env=env,capture_output=True,timeout=120)
        report=json.loads((p/"drc.json").read_text());summary=summarize_drc(report,proc.returncode)
        if any((p/n).read_bytes()!=b for n,b in files.items()):raise ValueError("Original CAD modified.")
    board=_parse_native(files["Switches.kicad_pcb"],"kicad_pcb");ids={}
    for kind in ("segment","zone"):
        for v in _children(board,kind):
            stamp=_children(v,"tstamp")+_children(v,"uuid")
            if len(stamp)==1:ids[uuid(stamp[0][1])]=(kind,None)
    for f in _children(board,"footprint"):
        for pad in _children(f,"pad"):
            stamp=_children(pad,"tstamp")+_children(pad,"uuid")
            if len(stamp)==1:ids[uuid(stamp[0][1])]=("pad",_field(f,"Reference")+"."+_literal(pad[1]))
    rows=[]
    for v in report["unconnected_items"]:
        ends=[]
        for p in v["items"]:
            label=re.search(r"\[([^\]]+)\]",p["description"])
            ident=p.get("uuid")
            if label is None or ident not in ids:raise ValueError("DRC endpoint lacks exact board identity.")
            kind,pad=ids[ident];ends.append({"kind":kind,"pad":pad,"uuid":ident,"net":label.group(1),"pos_mm":p["pos"]})
        if len(ends)!=2 or ends[0]["net"]!=ends[1]["net"] or ends[0]["net"] not in mating:raise ValueError("DRC endpoint net differs.")
        net=ends[0]["net"];direct=any({v["pad"] for v in ends}==set(pair) for pair in mating[net])
        rows.append({"net":net,"ends":ends,"literal_mating_contacts":mating[net],"DRC_directly_between_mating_pads":direct})
    if summary["exit_code"]!=5 or len(rows)!=16 or set(v["net"] for v in rows)!=set(mating):raise ValueError("Original DRC net population differs.")
    return {"scope":"original_DRC_endpoint_identity_and_literal_mating_net_attribution_only","summary":summary,
            "rows":rows,"all_labels_have_literal_mating_contacts":True,"copper_continuity_verified":False,
            "actual_installed_mating_connection_qualified":False,"source_certified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory),indent=2,allow_nan=False))
