"""Exact manufacturer LM4040-NB5P0 reference model and package evidence.

The source's two abstract symbol terminals and PCB pad labels are distinct
from physical TO-92 numbering. Record the pinned datasheet pin function and
board geometry, not physical assembly certification. Attempt the original
unencrypted model without invented elements; preserve native refusal and any
explicit compatibility-mode result separately.
"""
import argparse
import ctypes as c
from hashlib import sha256
import json
import math
from pathlib import Path
import subprocess
import sys
import zipfile
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from circuit2dsp.spice_runtime import load_spice
from scripts.check_codex_5f1_dc import Vec
from circuit2dsp.native_hierarchy_source import _parse_native,_literal
from circuit2dsp.native_pcb_pair import _children,_field
from scripts.check_len_attenuverter_intake import pinned
from scripts.check_len_attenuverter_topology import measure as source_review

PDF_SHA="c06c6337438bd950ee514ddd863070ab505f5d90e2dabf9ffc4c4a0843058ff6"
ZIP_SHA="3e28d84e3f1f420f22b60b555215ed96fe4c66de935081f22ce517d44fc98bc6"
MODEL_SHA="56c5fa10de473668e72f68819d973db68552e1cceaa2ec82051f38ada5bec278"
MEMBER="LM4040-NB5P0_PSPICE_TRANS/LM4040_NB5P0_TRANS.lib"
CURRENTS=(100e-6,.5e-3,1e-3,1.5e-3,3e-3,10e-3)
CORNERS=(-1,0,1)
PROBES=("ref","vtest#branch")


def vendor_assets(pdf,archive):
    if sha256(Path(pdf).read_bytes()).hexdigest()!=PDF_SHA or sha256(Path(archive).read_bytes()).hexdigest()!=ZIP_SHA:
        raise ValueError("Require exact reviewed TI PDF and unencrypted model archive.")
    with zipfile.ZipFile(archive) as z:
        if set(n for n in z.namelist() if not n.endswith("/"))!={MEMBER}:raise ValueError("Unexpected vendor archive member.")
        b=z.read(MEMBER)
    if sha256(b).hexdigest()!=MODEL_SHA:raise ValueError("Exact vendor model hash differs.")
    d=subprocess.check_output(["pdftotext","-layout",str(pdf),"-"],text=True,timeout=30)
    required=("LM4040BIZ-5.0/NOPB","3-Pin TO-92","Anode          2               3",
              "Cathode        1               2","LM4040-N-5.0","74                 15","LM4040BIZ","±10")
    if any(t not in d for t in required):raise ValueError("Reviewed datasheet fields differ.")
    lines=b.splitlines()
    nonascii=[i for i,line in enumerate(lines,1) if any(x>127 for x in line)]
    if nonascii!=[23] or not lines[22].startswith(b"* Datasheet:"):
        raise ValueError("Unexpected non-ASCII model record.")
    # The only non-ASCII bytes are in a verified copyright/reference comment;
    # leave every electrical statement unchanged and omit that comment.
    model="\n".join(line.decode("ascii") for i,line in enumerate(lines,1) if i!=23)
    if model.count(".SUBCKT LM4040_NB5P0 V+ V-  PARAMS: TOL=0")!=1:raise ValueError("Vendor model port declaration differs.")
    return model


def board_evidence(data,ledger):
    root=_parse_native(data,"kicad_pcb");rows=[]
    src={v["ref"]:v for v in ledger}
    for ref,positive,negative,r in (("U3","+5VREF","GND","R1"),("U4","GND","-5VREF","R2")):
        if src[ref]["manufacturer_part"]!="LM4040BIZ-5.0/NOPB" or src[ref]["contacts"]!={"1":positive,"2":negative}:
            raise ValueError("Original symbol reference contact differs.")
        rr=src[r]
        if rr["value"]!="4K7" or rr["contacts"]!={"1":"+12V" if r=="R1" else "-12V","2":"+5VREF" if r=="R1" else "-5VREF"}:
            raise ValueError("Reference series resistor differs.")
        f,=[x for x in _children(root,"footprint") if _field(x,"Reference")==ref]
        if _literal(f[1])!="-lmp-misc:TO-92-2_Inline":raise ValueError("Reference footprint differs.")
        pads=[]
        for p in _children(f,"pad"):
            at,=_children(p,"at");nets=_children(p,"net")
            pads.append({"label":_literal(p[1]),"type":p[2],"local_x_mm":float(at[1]),"local_y_mm":float(at[2]),
                         "net":_literal(nets[0][2]) if nets else None})
        pads.sort(key=lambda x:x["local_x_mm"])
        if ([x["label"] for x in pads]!=["","1","2"] or any(x["type"]!="thru_hole" or x["local_y_mm"]!=0 for x in pads)
                or [x["net"] for x in pads]!=[None,positive,negative]):
            raise ValueError("Reference footprint numbered/unassigned contacts differ.")
        flat=[v for v in _children(f,"fp_line") if _children(v,"layer")==[["layer","\"F.Fab\""]]
              and _children(v,"start")[0][2]==_children(v,"end")[0][2]=="1.6"]
        if len(flat)!=1:raise ValueError("Reviewed flat side geometry differs.")
        rows.append({"ref":ref,"source_symbol_cathode_label":"1","source_symbol_anode_label":"2",
                     "board_pads":pads,"local_flat_side_y_mm":1.6,
                     "intended_geometry_consistent_with_TO92_bottom_view_reoriented":True,
                     "physical_orientation_verified":False})
    return rows


def deck(model,current,tol):
    if current not in CURRENTS or tol not in CORNERS:raise ValueError("Explicit model current/corner required.")
    return ["TI unencrypted LM4040-NB5P0 shunt DC diagnostic",
            f"IIN 0 cathode DC {current:.17g}","VTEST cathode ref 0",
            f"XREF ref 0 LM4040_NB5P0 PARAMS: TOL={tol}",
            *model.strip().splitlines(),".temp 25",".op",".end"]


def worker(lines,compatibility):
    if type(compatibility) is not bool or not isinstance(lines,list) or not all(type(x) is str and "\n" not in x for x in lines) or lines[-2:]!=[".op",".end"]:
        raise ValueError("Invalid authored DC deck.")
    logs=[]
    cbtype=c.CFUNCTYPE(c.c_int,c.c_char_p,c.c_int,c.c_void_p)
    def collect(line,_ident,_user):logs.append(line.decode(errors="replace"));return 0
    cb=cbtype(collect);lib=load_spice()
    lib.ngSpice_Init.argtypes=[cbtype,*([c.c_void_p]*6)]
    if lib.ngSpice_Init(cb,None,None,None,None,None,None)!=0:raise RuntimeError("ngspice initialization failed.")
    lib.ngSpice_Circ.argtypes=[c.POINTER(c.c_char_p)];lib.ngSpice_Command.argtypes=[c.c_char_p]
    lib.ngGet_Vec_Info.argtypes=[c.c_char_p];lib.ngGet_Vec_Info.restype=c.POINTER(Vec)
    if compatibility and lib.ngSpice_Command(b"set ngbehavior=ps")!=0:raise RuntimeError("PSpice compatibility setting refused.")
    a=(c.c_char_p*(len(lines)+1))(*(r.encode("ascii") for r in lines),None)
    if lib.ngSpice_Circ(a)!=0 or lib.ngSpice_Command(b"run")!=0:
        return {"status":"refused","reason":"operating point failed","diagnostics":logs[-10:]}
    values={}
    for name in PROBES:
        v=lib.ngGet_Vec_Info(name.encode())
        if not v or v.contents.length!=1 or not v.contents.real or not math.isfinite(float(v.contents.real[0])):
            return {"status":"refused","reason":"missing real operating point","diagnostics":logs[-10:]}
        values[name]=float(v.contents.real[0])
    return {"status":"observed","values":values,"warnings":[l for l in logs if "warning" in l.lower() or "error" in l.lower()]}


def observe(lines,compatibility):
    try:
        p=subprocess.run([sys.executable,"-m","scripts.check_len_attenuverter_reference","--worker"],
                         input=json.dumps({"lines":lines,"compatibility":compatibility}),text=True,capture_output=True,
                         cwd=ROOT,check=True,timeout=45)
        return json.loads(p.stdout)
    except (ValueError,subprocess.SubprocessError) as e:
        return {"status":"refused","reason":"isolated worker refused","diagnostics":[(getattr(e,"stderr","") or str(e))[-400:]]}


def measure(directory,pdf,archive):
    source=source_review(directory);files=pinned(directory)
    geometry=board_evidence(files["Attenuverter.kicad_pcb"],source["ledger"])
    model=vendor_assets(pdf,archive)
    native=observe(deck(model,CURRENTS[0],0),False)
    compatible=observe(deck(model,CURRENTS[0],0),True)
    # Prefer unchanged native execution if it actually observes an operating
    # point; compatibility mode is a separate diagnostic if native refuses.
    mode=False if native["status"]=="observed" else True if compatible["status"]=="observed" else None
    rows=[]
    if mode is not None:
        for current in CURRENTS:
            for tol in CORNERS:
                result=observe(deck(model,current,tol),mode)
                row={"current_a":current,"model_TOL":tol,"observation":result}
                if result["status"]=="observed":
                    vals=result["values"]
                    row["current_matches_bench"]=abs(vals["vtest#branch"]-current)<=1e-8
                    if current==100e-6:
                        row["within_datasheet_B_initial_25C_100uA"]=abs(vals["ref"]-5)<=.01
                rows.append(row)
    return {"scope":"exact_TI_LM4040_NB5P0_original_model_standalone_DC_and_footprint_evidence_only",
            "part":"LM4040BIZ-5.0/NOPB","datasheet":"SNOS633N August 2025",
            "datasheet_url":"https://www.ti.com/lit/ds/symlink/lm4040-n.pdf","datasheet_sha256":PDF_SHA,
            "model_archive_url":"https://www.ti.com/lit/zip/SNOM508","model_archive_sha256":ZIP_SHA,
            "model_member_sha256":MODEL_SHA,"transport_normalization":"line endings normalized; only non-ASCII datasheet citation comment line 23 omitted; electrical statements unchanged","datasheet_TO92_pin_functions":{"1":"float_or_anode","2":"cathode","3":"anode"},
            "datasheet_B_initial_25C_100uA_v":5,"datasheet_B_initial_25C_tolerance_v":.01,
            "datasheet_recommended_reverse_current_a":[74e-6,.015],"board_reference_geometry":geometry,
            "native_attempt":native,"explicit_ps_compatibility_attempt":compatible,"selected_compatibility_mode":mode,
            "operating_points":rows,"source_certified":False,"actual_reference_in_circuit_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path);p.add_argument("--pdf",type=Path)
    p.add_argument("--archive",type=Path);p.add_argument("--worker",action="store_true");a=p.parse_args()
    if a.worker:
        r=json.load(sys.stdin);print(json.dumps(worker(r["lines"],r["compatibility"]),allow_nan=False))
    else:
        if not a.directory or not a.pdf or not a.archive:p.error("Require exact pinned source/PDF/archive.")
        print(json.dumps(measure(a.directory,a.pdf,a.archive),indent=2,allow_nan=False))
