"""Exact Wavefolder transistor datasheet and local numbered-pad audit.

Manufacturer ordering and pin geometry are not a model or assembly proof.
Record the actual manufacturer-model search outcome without substituting a die,
other vendor or family model.
"""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from circuit2dsp.native_hierarchy_source import _parse_native,_literal
from circuit2dsp.native_pcb_pair import _children,_field
from circuit2vult.kicad import parse_kicad_xml
from scripts.check_len_wavefolder_intake import pinned
from scripts.check_len_wavefolder_topology import review
PDFS={"onsemi-2n3906.pdf":"907fbb89066450f3c208a32b359f7a05a47125350978727c5d3a2244aa5aedcf",
      "central-2n3903.pdf":"08e01d027b562a439cd4e82f8f445c645b7ce167755d55460dd93692fb00d1dc"}
PAGES={"central-spice-index.html":"b95869e4313015dc04cd4eb0f685d9d38e59d4a6c8d1c0925e4d795df9090e5e",
       "central-2n3904-filter.html":"9adb59112a45745a498cc4892713bf57b3168ff175cc486d00f48fe5f4dc0d9e",
       "onsemi-model-index.html":"01d137feef301b2a7bf67583bb6961760fd2bfe5f4eedf403f5be55aabe85cf3"}
def checked(directory,hashes):
    result={}
    for n,d in hashes.items():
        p=Path(directory)/n
        if p.is_symlink() or not p.is_file():raise ValueError("Missing pinned manufacturer evidence.")
        b=p.read_bytes()
        if sha256(b).hexdigest()!=d:raise ValueError("Pinned manufacturer bytes differ: "+n)
        result[n]=b
    return result
def board_transistors(board,ledger):
    r=_parse_native(board,"kicad_pcb");nets={int(x[1]):_literal(x[2]) for x in _children(r,"net")}
    expected={x["ref"]:x["contacts"] for x in ledger if x["ref"] in [f"Q{i}" for i in range(1,9)]}
    rows=[]
    for f in _children(r,"footprint"):
        ref=_field(f,"Reference")
        if ref not in expected:continue
        if _literal(f[1])!="-lmp-misc:TO-92_Inline_Wide":raise ValueError("Original numbered footprint differs.")
        pads=[]
        for p in _children(f,"pad"):
            pin=_literal(p[1]);at,=_children(p,"at");net,=_children(p,"net")
            if nets[int(net[1])]!=_literal(net[2]) or nets[int(net[1])]!=expected[ref].get(pin):
                raise ValueError("Selected numbered transistor contact differs.")
            pads.append({"pin":pin,"shape":p[3],"local_xy_mm":[float(at[1]),float(at[2])],"net":nets[int(net[1])]})
        pads.sort(key=lambda v:v["pin"])
        if [(v["pin"],v["shape"],v["local_xy_mm"]) for v in pads]!=[("1","rect",[0.,0.]),("2","circle",[2.54,0.]),("3","circle",[5.08,0.])]:
            raise ValueError("Original numbered pad geometry differs.")
        silk=[(s,e) for line in _children(f,"fp_line") if _children(line,"layer")==[["layer",'"F.SilkS"']]
              for s in _children(line,"start") for e in _children(line,"end")]
        if not any(s[1:]==["0.74","1.85"] and e[1:]==["4.34","1.85"] for s,e in silk):
            raise ValueError("Reviewed flat-side silkscreen line differs.")
        rows.append({"ref":ref,"pads":pads,"flat_side_line_local":[[.74,1.85],[4.34,1.85]]})
    if {x["ref"] for x in rows}!=set(expected) or len(rows)!=8:raise ValueError("Selected transistor footprint population differs.")
    return sorted(rows,key=lambda v:v["ref"])
def measure(directory):
    files=pinned(directory);checked(directory,PDFS);pages=checked(directory,PAGES)
    pnp=subprocess.check_output(["pdftotext","-layout",str(Path(directory)/"onsemi-2n3906.pdf"),"-"],text=True,timeout=30,stderr=subprocess.PIPE)
    npn=subprocess.check_output(["pdftotext","-layout",str(Path(directory)/"central-2n3903.pdf"),"-"],text=True,timeout=30,stderr=subprocess.PIPE)
    if "2N3906TAR" not in pnp or "TO-92" not in pnp or "2N3904" not in npn or any(v not in npn for v in ("1) Emitter","2) Base","3) Collector","PBFREE")):
        raise ValueError("Reviewed exact datasheet fields differ.")
    search=pages["central-2n3904-filter.html"]
    if b"CP392V-2N3904" not in search or b"CP392.LIB" not in search or b"Chip_Packaging" not in search or b"Bare die" not in search or search.count(b"<tr ")!=1:
        raise ValueError("Exact manufacturer model search outcome differs.")
    if b"<span>2N3906T</span>" not in pages["onsemi-model-index.html"]:raise ValueError("Expected onsemi model index context missing.")
    with TemporaryDirectory() as tmp:
        p=Path(tmp);n="Wavefolder.kicad_sch";(p/n).write_bytes(files[n]);env=dict(os.environ)
        for k in ("XDG_CACHE_HOME","XDG_CONFIG_HOME","XDG_DATA_HOME"):
            q=p/k;q.mkdir();env[k]=str(q)
        proc=subprocess.run(["kicad-cli","sch","export","netlist","--format","kicadxml","-o","fresh.xml",n],cwd=p,env=env,capture_output=True,check=True,timeout=60)
        if proc.stdout.strip() or proc.stderr.strip() or (p/n).read_bytes()!=files[n]:raise ValueError("Original source export changed.")
        xml=(p/"fresh.xml").read_bytes()
    ledger=review(xml)["ledger"];root=parse_kicad_xml(xml);parts={}
    for c in root.findall("components/comp"):
        ref=c.get("ref")
        if ref not in [f"Q{i}" for i in range(1,9)]:continue
        f={v.get("name"):v.text for v in c.findall("fields/field")}
        expected=("ON Semiconductor / Fairchild","2N3906TAR") if int(ref[1:])%2 else ("Central Semiconductor","2N3904 PBFREE")
        if (f.get("Manufacturer"),f.get("ManufacturerPartNum"))!=expected:raise ValueError("Original manufacturer identity differs.")
        parts[ref]={"manufacturer":expected[0],"part":expected[1],"literal_datasheet_url":f.get("Datasheet")}
    if len(parts)!=8:raise ValueError("Incomplete exact transistor manufacturer inventory.")
    return {"scope":"exact_transistor_manufacturer_pin_and_model_access_review_only","pdf_sha256":PDFS,"manufacturer_page_sha256":PAGES,
        "original_manufacturer_fields":parts,
        "manufacturer_sources":{"pnp_datasheet":"https://www.onsemi.com/download/data-sheet/pdf/2n3906-d.pdf","npn_datasheet":"https://my.centralsemi.com/datasheets/2N3903.PDF",
             "pnp_model_index":"https://www.onsemi.com/design/technical-documentation?rpn=2N3906T&type=models",
             "npn_model_search":"https://my.centralsemi.com/content/engineering/spicemodels/index.php?task=filterList"},
        "datasheet_pin_review":{"pnp":{"part":"2N3906TAR","package":"TO-92","diagram_lead_order":["E","B","C"],"pdf_page":2},
             "npn":{"part":"2N3904 PBFREE","package":"TO-92","pin_functions":{"1":"E","2":"B","3":"C"},"pdf_page":2,"PBFREE_order_suffix_confirmed":True}},
        "board_numbered_transistor_contacts":board_transistors(files["Wavefolder.kicad_pcb"],ledger),
        "source_npn_datasheet_manufacturer_conflict":True,
        "model_search":{"pnp_exact_download":"not_obtained","npn_exact_download":"not_obtained",
             "npn_returned_candidate":"CP392V-2N3904 / CP392.LIB bare die","candidate_used":False,
             "absence_of_model_not_proven":True},
        "original_board_comparison_refusal":"Anonymous electrical board pad.","actual_transistor_model_qualified":False,
        "whole_circuit_DSP_qualified":False,"source_certified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory),indent=2,allow_nan=False))
