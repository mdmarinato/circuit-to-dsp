"""Pin the actual linked TL071 family model and test unmodified engine support."""
import argparse
import ctypes as ct
import json
import subprocess
import sys
import zipfile
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from circuit2dsp.spice_runtime import load_spice
from scripts.check_codex_5f1_dc import Vec

ZIP_SHA = "cecc3ed493bfba28a612e60eb0398bf06438ef66f8760b700164783f7a345645"
MODEL_SHA = "53cec1f241c20b0e62d415949e05b22224494e459c5e15ece76cbfc94d984768"
PDF_SHA = "e884f5ddb351d5652c811182d05e696dc57f101c3c7a40b63f23d072e3b9136a"
PRIOR = "33512c723258ce77353ff01a90354451936348d45a1e8dbf11e857b11328d313"


def verified_model(directory):
    directory = Path(directory)
    for name, sha in (("SLOJ066.zip",ZIP_SHA),("tl071.pdf",PDF_SHA)):
        p = directory/name
        if p.is_symlink() or not p.is_file() or sha256(p.read_bytes()).hexdigest()!=sha:
            raise ValueError("Require exact linked vendor asset")
    with zipfile.ZipFile(directory/"SLOJ066.zip") as z:
        if z.namelist()!=["TL071.301"]:
            raise ValueError("Unexpected model archive members")
        raw=z.read("TL071.301")
    if sha256(raw).hexdigest()!=MODEL_SHA or not raw.endswith(b"\x1a") or raw.count(b"\x1a")!=1:
        raise ValueError("Original model or DOS transport marker differs")
    return raw[:-1].decode("ascii").replace("\r","")


def engine_probe(model):
    signals = ["Unmodified TL071 follower source probe", "Vstim sig 0 AC 1",
               "Vp vp 0 15", "Vn vn 0 -15","Xbuffer sig out vp vn out TL071",
               "Rload out 0 10k", *model.strip().splitlines(), ".end"]
    lib=load_spice()
    logs=[]
    callback_type=ct.CFUNCTYPE(ct.c_int,ct.c_char_p,ct.c_int,ct.c_void_p)
    def receive(line,_ident,_user):
        logs.append(line.decode(errors="replace"))
        return 0
    callback=callback_type(receive)
    lib.ngSpice_Init.argtypes=[callback_type,*([ct.c_void_p]*6)]
    if lib.ngSpice_Init(callback,None,None,None,None,None,None)!=0:
        raise RuntimeError("ngspice initialization refused")
    lib.ngSpice_Circ.argtypes=[ct.POINTER(ct.c_char_p)]
    lib.ngSpice_Command.argtypes=[ct.c_char_p]
    lib.ngGet_Vec_Info.argtypes=[ct.c_char_p]
    lib.ngGet_Vec_Info.restype=ct.POINTER(Vec)
    arr=(ct.c_char_p*(len(signals)+1))(*(s.encode("ascii") for s in signals),None)
    circ=lib.ngSpice_Circ(arr)
    ac=lib.ngSpice_Command(b"ac lin 1 1000 1000") if circ==0 else None
    v=lib.ngGet_Vec_Info(b"v(out)") if ac==0 else None
    relevant=[s for s in logs if any(term in s.lower() for term in ("poly","xspice","error","no circuit"))]
    # Return the refusal, rather than silently translating.
    return {"circ_return":circ,"ac_return":ac,"output_vector_available":bool(v and v.contents.length==1),
            "engine_diagnostics":relevant}


def measure(directory):
    raw=(ROOT/"database/source-revision-audits/bmc080-visible-connectivity-763.json").read_bytes()
    if sha256(raw).hexdigest()!=PRIOR:
        raise ValueError("Original channel source differs")
    model=verified_model(directory)
    text=subprocess.check_output(["pdftotext","-f","3","-l","3","-layout",str(directory/"tl071.pdf"),"-"],
                                 text=True,timeout=30)
    flat=" ".join(text.split())
    for phrase in ("Table 4-1. Pin Functions: TL071x","IN– 4 3 2 2","IN+ 3 1 3 3",
                   "OUT 1 4 6 6","VCC– 2 2 4 4","VCC+ 5 5 7 7","NC — — 8 8","NC — — 1 1","NC — — 5 5"):
        if phrase not in flat:
            raise ValueError("Exact pin table differs")
    proc=subprocess.run([sys.executable,"-m","scripts.check_bmc080_tl071_source","--probe"],
                        input=model,text=True,capture_output=True,check=True,cwd=ROOT,timeout=30)
    result=json.loads(proc.stdout)
    return {"scope":"BMC080_linked_TL071_family_model_source_and_original_engine_probe",
            "prior_receipt_sha256":PRIOR,"archive_sha256":ZIP_SHA,"model_sha256":MODEL_SHA,
            "datasheet_sha256":PDF_SHA,"model_member":"TL071.301","model_nominal_rails_v":[-15,15],
            "model_nominal_date":"1989-06-16","model_subcircuit_order":["noninverting","inverting","positive_supply","negative_supply","output"],
            "datasheet_page":3,"candidate_P_package_pin_roles_match":{"inverting":2,"noninverting":3,"output":6,"rails":[7,4],"source_open_pins":[1,5,8]},
            "unmodified_engine_probe":result,"actual_fitted_manufacturer_and_grade_qualified":False,
            "actual_package_and_readout_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path);p.add_argument("--probe",action="store_true");a=p.parse_args()
    if a.probe:
        print(json.dumps(engine_probe(sys.stdin.read()),allow_nan=False))
    else:
        if a.directory is None:p.error("--directory required")
        print(json.dumps(measure(a.directory),sort_keys=True,separators=(",",":"),allow_nan=False))
