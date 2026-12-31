"""Pin exact vendor model archives, preserve encrypted/access and parser refusals."""
import argparse,ctypes as c,json,subprocess,sys
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_vco2131_topology import measure as topology
from circuit2dsp.spice_runtime import load_spice

ASSETS={
 "slom256.zip":("72331e9df3b3e56bbf160a191964fcd1b759eb7fea35e047b9937faae61e02e1","LM4040C25_PSPICE_TRANS/LM4040C25_TRANS.lib","02ca20af87abb6b4ed8855672af50c91fe2ce795438501db9263468c7b6d4713"),
 "slom290.zip":("9ef310ebff1e7633664996cd1ff9b2c437dc1b7c10f67b87d015889713300d29","LM4040C25_TINA_TRANS/LM4040C25_TRANS.LIB","abea08908e21a3ecc63906fedcb2ce20cf8b819bb771a02bdd8d6753fb47e826"),
 "scem774.zip":("b2bda1e76811512fe2b71da4f56501b55354d3dcf5e58fe3a97508135803fc02","SN74HCS74.CIR","302980315bc7b7530ba1f3ae3592f2ceb7a2d52c35791770e0ca9c1f6f27cad1")}
PDFS={"lm4040.pdf":"0a502243bdc01b8fe51f6952509226b5015b13fa2c61cc5a843a24318f489911",
      "sn74hcs74.pdf":"539992c18c14f387758a93f4ee10a7b79ef5758119061df398aa9c502a54b0d0"}


def worker(model,mode):
    if mode not in ("native","ps"):raise ValueError("Unknown simulator mode")
    logs=[];callback_type=c.CFUNCTYPE(c.c_int,c.c_char_p,c.c_int,c.c_void_p)
    def log(s,_id,_user):logs.append(s.decode(errors="replace"));return 0
    cb=callback_type(log);lib=load_spice();lib.ngSpice_Init.argtypes=[callback_type,*([c.c_void_p]*6)]
    lib.ngSpice_Init(cb,None,None,None,None,None,None)
    if mode=="ps":lib.ngSpice_Command(b"set ngbehavior=ps")
    with TemporaryDirectory() as tmp:
        p=Path(tmp);src=p/"logic.cir";out=p/"trace.txt"
        raw=("Forced SN74HCS74 divide-by-two startup control\nVcc vcc 0 5\n"
          "Vclk clk 0 PULSE(0 5 2u 1n 1n 10u 20u)\nVclr clr 0 PWL(0 0 0.5u 0 0.501u 5)\n"
          "Xflip qn clk clr vcc q qn vcc 0 SN74HCS74\nRload q 0 18k\n"+model+"\n.end\n")
        src.write_text(raw)
        for op in (f"source {src}","tran 20n 120u 0 20n",f"wrdata {out} v(clk) v(q) v(qn)"):
            lib.ngSpice_Command(op.encode())
        produced=out.is_file() and out.stat().st_size>0
    if produced:return {"status":"observed_unqualified","trace_produced":True}
    missing=any("unable to find definition of model" in s and "xfer_estd_thr" in s for s in logs)
    parser=any("circuit not parsed" in s for s in logs)
    return {"status":"refused","trace_produced":False,"missing_table_transfer_model":missing,"circuit_not_parsed":parser}


def measure(directory):
    topology(directory);members={};inventory=[]
    for name,(archive_hash,member,member_hash) in ASSETS.items():
        p=directory/name
        if sha256(p.read_bytes()).hexdigest()!=archive_hash:raise ValueError("Exact vendor archive differs.")
        with ZipFile(p) as z:b=z.read(member)
        if sha256(b).hexdigest()!=member_hash:raise ValueError("Exact vendor model member differs.")
        members[name]=b
        inventory.append({"archive":name,"archive_sha256":archive_hash,"member":member,"member_sha256":member_hash})
    for name,digest in PDFS.items():
        raw=(directory/name).read_bytes()
        if sha256(raw).hexdigest()!=digest or not raw.startswith(b"%PDF"):raise ValueError("Exact manufacturer datasheet differs.")
    if b"$CDNENCSTART" not in members["slom256.zip"] or not members["slom290.zip"].startswith(b"<Encrypted Library>"):
        raise ValueError("Expected exact encrypted model boundary differs.")
    model=members["scem774.zip"].decode("ascii")
    if not model.startswith(".SUBCKT SN74HCS74 Data CLK CLR PRE Q Q_N VCC GND"):
        raise ValueError("Exact vendor model interface differs.")
    rows=[]
    for mode in ("native","ps"):
        try:
            r=subprocess.run([sys.executable,"-m","scripts.check_len_vco2131_vendor_availability","--worker"],
                input=json.dumps({"model":model,"mode":mode}),text=True,capture_output=True,cwd=ROOT,check=True,timeout=20)
            obs=json.loads(r.stdout)
        except subprocess.TimeoutExpired:obs={"status":"refused","reason":"isolated worker timeout","trace_produced":False}
        rows.append({"mode":mode,"observation":obs})
    if any(x["observation"]["status"]!="refused" or x["observation"]["trace_produced"] for x in rows):
        raise ValueError("Original model behavior differs; review rather than preserve stale refusal.")
    return {"scope":"exact_vendor_model_availability_and_execution_boundaries",
            "official_product_pages":["https://www.ti.com/product/LM4040","https://www.ti.com/product/SN74HCS74"],
            "assets":inventory,"datasheet_sha256":PDFS,"LM4040C25_PSpice_encrypted":True,"LM4040C25_TINA_encrypted":True,
            "encrypted_models_executed":False,"SN74HCS74_readable_behavioral_model":True,
            "suboscillator_test_forced_clear_at_start":True,"original_B_inputs_clear_preset_high":True,
            "raw_logic_model_attempts":rows,"actual_logic_model_execution_qualified":False,
            "actual_reference_in_circuit_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path);p.add_argument("--worker",action="store_true");a=p.parse_args()
    if a.worker:print(json.dumps(worker(**json.load(sys.stdin)),allow_nan=False))
    elif a.directory:print(json.dumps(measure(a.directory),sort_keys=True,separators=(",",":"),allow_nan=False))
    else:p.error("Require pinned original sources and vendor archives")
