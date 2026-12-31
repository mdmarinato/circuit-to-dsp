"""Pinned InterFET J309 model-envelope DC device diagnostic, not a physical S&H."""
import argparse,csv,io,itertools,json,math,re,subprocess,sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_noise_sh_intake import pinned,inventory
from scripts.check_len_noise_sh_wire_graph import measure as graph
from scripts import check_len_lfo_analog_threshold as worker

PDF_SHA="ab2ae384ea84b31e94311a109efd0b07e09279c2364e43fc059f53e4338508cb"
URL="https://interfet.com/wp-content/uploads/jfet-spice-modeling-ctc-023-interfet.pdf"
PROBES=("i(vdrain)","i(vgate)")
VGS=(0.,-.5,-1.,-2.,-3.,-4.)
VDS=(.1,1.,3.,5.)
LIMIT=1e-9

def audit(directory):
    files=pinned(directory);inv=inventory(files);g=graph(directory)["graph"]["pin_partitions"]
    q=next(r for r in inv["rows"]if r["reference"]=="Q3")
    b=next(r for r in csv.DictReader(io.StringIO(files["Noise-SH-BOM.csv"].decode()))if r["Ref"]=="Q3")
    if q["value"]!="J309"or b["Value"]!="J309"or b["ManuPartNum"]!="J309"or b["Manufacturer"]!="InterFET":
        raise ValueError("Original J309 manufacturer boundary differs")
    groups=(("Q3.1","U4.8","U4.9","R15.2"),("Q3.2","U4.12","C15.1"),("Q3.3","R15.1","D5.2"))
    ids={};qnames={}
    for i,p in enumerate(g):
        for r in p["pins"]:
            k=r["reference"]+"."+r["pin"];ids[k]=i
            if r["reference"]=="Q3":qnames[r["pin"]]=r["pin_name"]
    if qnames!={"1":"S","2":"D","3":"G"}or any(len({ids[x]for x in group})!=1 for group in groups):
        raise ValueError("Original J309 terminal map differs")
    return [list(x)for x in groups]

def source_models(path):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=PDF_SHA:raise ValueError("Exact InterFET documentation differs")
    s=subprocess.check_output(["pdftotext","-layout",str(path),"-"],text=True,timeout=20)
    section=s.split("Table 1: N0072SL Geometry SPICE Models(1)",1)[1].split("Table 1:",1)[0]
    if "Suggested GMin = 102f"not in section:raise ValueError("Manufacturer GMin differs")
    out={}
    for row in re.findall(r'^\.MODEL J309-[LMH] njf [^\n]+',section,re.M):
        name=row.split()[1];params=dict(v.split("=")for v in row.split()[3:])
        if set(params)!={"VTO","BETA","LAMBDA","CGD","CGS","PB","IS","MFG"}or params["MFG"]!="InterFET":raise ValueError("Invalid exact J309 model row")
        out[name]=params
    if set(out)!={"J309-L","J309-M","J309-H"}:raise ValueError("Missing exact J309 corner rows")
    return out

def numeric(t):
    scales={"u":1e-6,"m":1e-3,"p":1e-12,"f":1e-15}
    return float(t[:-1])*scales[t[-1]] if t[-1]in scales else float(t)

def deck(name,params,vgs,vds,wrong=False):
    # MFG is documentary metadata, excluded from executable model syntax
    # rather than change any numeric parameter. Preserve it in the receipt.
    model=" ".join(k+"="+("0"if wrong and k=="VTO" else v)for k,v in params.items()if k!="MFG")
    return ["Manufacturer J309 DC device comparison",f"Vdrain d 0 {vds:.17g}",f"Vgate g 0 {vgs:.17g}",
            f"Jtest d g 0 {name}",f".model {name} njf ({model})",".options gmin=102f", ".temp 27",".op",".end"]

def reference(params,vgs,vds):
    vov=vgs-numeric(params["VTO"])
    if vov<=0:return 0.
    b=numeric(params["BETA"]);l=numeric(params["LAMBDA"])
    core=vov*vov if vds>=vov else vds*(2*vov-vds)
    return b*core*(1+l*vds)

def run(lines):
    result=subprocess.run([sys.executable,"-m","scripts.check_len_noise_sh_j309","--worker"],input=json.dumps(lines),text=True,capture_output=True,cwd=ROOT,check=True,timeout=30)
    return json.loads(result.stdout)

def measure(directory,pdf):
    source=audit(directory);models=source_models(pdf);rows=[]
    for name,params in models.items():
        for vgs,vds in itertools.product(VGS,VDS):
            o=run(deck(name,params,vgs,vds));drain=-o["values"][0];gate=-o["values"][1]
            want=reference(params,vgs,vds);e=abs(drain-want)
            rows.append({"model":name,"VGS_V":vgs,"VDS_V":vds,"actual_drain_A":drain,"actual_gate_A":gate,
                "channel_equation_A":want,"absolute_error_A":e,"pass":e<=LIMIT,"warnings":o["warnings"]})
    p=models["J309-M"];wrong=run(deck("J309-M",p,0.,3.,True));neg=abs(-wrong["values"][0]-reference(p,0.,3.))
    if neg<=LIMIT or not all(x["pass"]for x in rows):raise ValueError("J309 device comparison or mutant failed")
    return {"scope":"actual_pinned_manufacturer_J309_reference_device_DC_only","manufacturer_pdf_URL":URL,"manufacturer_pdf_sha256":PDF_SHA,
            "source_partition_witnesses":source,"model_names":sorted(models),"parameter_table_sha256":sha256(json.dumps(models,sort_keys=True,separators=(",",":")).encode()).hexdigest(),"manufacturer_metadata":"InterFET","manufacturer_suggested_gmin_S":102e-15,
            "numeric_model_parameters_preserved":True,"MFG_documentary_token_removed_only":True,"limit_A":LIMIT,
            "rows":rows,"observations":len(rows),"passes":sum(x["pass"]for x in rows),"wrong_VTO_zero_drain_error_A":neg,
            "actual_gate_leakage_qualified":False,"actual_JFET_sample_hold_qualified":False,
            "installed_J309_corner_verified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path);p.add_argument("--pdf",type=Path);p.add_argument("--worker",action="store_true");a=p.parse_args()
    if a.worker:worker.PROBES=PROBES;print(json.dumps(worker.worker(json.load(sys.stdin)),allow_nan=False))
    elif a.directory and a.pdf:print(json.dumps(measure(a.directory,a.pdf),sort_keys=True,separators=(",",":"),allow_nan=False))
    else:p.error("Require original source directory and exact manufacturer PDF")
