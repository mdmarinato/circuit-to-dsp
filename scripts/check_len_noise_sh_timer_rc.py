"""Conditional original timing RC intervals, not an ICM7556 implementation."""
import argparse,csv,io,itertools,json,math,subprocess,sys
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from circuit2dsp.spice_runtime import load_spice
from scripts.check_len_noise_sh_intake import pinned,inventory
from scripts.check_len_noise_sh_wire_graph import measure as graph
from scripts.check_len_noise_sh_header_boundary import measure as header
URL="https://www.renesas.com/en/document/dst/icm7555-icm7556-datasheet?r=528316"
POTS=(0,100000,1000000)
RA_FIXED=4700
RB=1500
CA=4.7e-6
RMONO=82000
CMONO=1e-6
RAILS=(11.,12.)
LIMIT=1e-5

def audit(directory):
    files=pinned(directory);inv=inventory(files);g=graph(directory)["graph"]["pin_partitions"]
    values={r["reference"]:r["value"]for r in inv["rows"]}
    for ref,v in (("RV7","1M"),("R26","4K7"),("R20","1K5"),("C8","4U7"),("R21","82K"),("C9","1U"),("U3","ICM7556")):
        if values[ref]!=v:raise ValueError("Original timer timing value differs")
    bom=list(csv.DictReader(io.StringIO(files["Noise-SH-BOM.csv"].decode())))
    if next(r["ManuPartNum"]for r in bom if r["Ref"]=="U3")!="ICM7556IPDZ"or next(r["Value2"]for r in bom if r["Ref"]=="RV7")!="LIN":raise ValueError("Exact timer/pot BOM differs")
    ids={}
    for i,p in enumerate(g):
        for r in p["pins"]:
            k=r["reference"]+"."+r["pin"];ids[k]=i
    groups=(("U3.14","U3.10","U3.4","R21.1","J10.12"),("J10.11","R26.1"),
            ("R26.2","U3.1","R20.1"),("U3.2","U3.6","R20.2","C8.1"),
            ("U3.7","C8.2","C9.2"),("U3.12","U3.13","R21.2","C9.1"))
    if any(len({ids[x]for x in g})!=1 for g in groups)or len({ids[g[0]]for g in groups})!=len(groups):
        raise ValueError("Original timer timing pin partitions differ")
    for p in ("3","11"):
        if g[ids["U3."+p]]["kind"]!="explicit_no_connect":raise ValueError("Original unused CV pin not explicitly marked")
    control=[x for x in header(directory)["conditional_mapping"]["control_pot_roles"]if x["pot"]=="RV7"]
    if [x["conditional_back_labels"]for x in control]!=[[],["+12V","RV-CLOCK-FREQ-1"],["RV-CLOCK-FREQ-2"]]or not control[0]["back_explicit_no_connect"]:
        raise ValueError("Conditional clock control mapping differs")
    return [list(x)for x in groups]

def ideal(mode,pot):
    if mode=="charge":return math.log(2)*(RA_FIXED+pot+RB)*CA
    if mode=="discharge":return math.log(2)*RB*CA
    if mode=="monostable":return math.log(3)*RMONO*CMONO
    raise ValueError("Unknown timing phase")

def deck(mode,pot,rail,wrong=False):
    if mode=="monostable":
        rows=[f"Vrail vdd 0 {rail}",f"R21 vdd timing {RMONO}",f"C9 timing 0 {CMONO}",".ic v(timing)=0"]
        return "\n".join(["Original conditional timer B charge",*rows,".end",""]),0.,rail*2/3
    initial=rail/3 if mode=="charge"else 2*rail/3
    target=2*rail/3 if mode=="charge"else rail/3
    rows=[f"Vrail vdd 0 {rail}",f"Rpot vdd rv {pot}"if pot else "Vshort vdd rv 0",
          f"R26 rv discharge {RA_FIXED}",f"R20 discharge timing {RB*(2 if wrong else 1)}",
          f"C8 timing 0 {CA}",f".ic v(timing)={initial:.17g}"]
    if mode=="discharge":rows.append("Vdischarge discharge 0 0")
    return "\n".join(["Original conditional timer A phase",*rows,".end",""]),initial,target

def worker(request):
    lib=load_spice();lib.ngSpice_Init(*([None]*7))
    def cmd(x):
        if lib.ngSpice_Command(x.encode()):raise RuntimeError("Native timer RC command failed")
    step=request["end_s"]/4000
    with TemporaryDirectory() as tmp:
        p=Path(tmp);(p/"in.cir").write_text(request["deck"]);out=p/"out.txt"
        cmd(f"source {p/'in.cir'}");cmd("set numdgt=16");cmd(f"tran {step:.17g} {request['end_s']:.17g} 0 {step:.17g} uic")
        cmd(f"wrdata {out} v(timing)");a=np.loadtxt(out)
    if a.ndim!=2 or a.shape[1]!=2 or not np.isfinite(a).all()or not np.all(np.diff(a[:,0])>0)or a[-1,0]<request["end_s"]-1e-12:
        raise ValueError("Incomplete timing trace")
    y=np.concatenate(([request["initial"]],a[:,1]));t=np.concatenate(([0.],a[:,0]));target=request["target"]
    if t[1]<=0:raise ValueError("Expected positive first UIC time")
    rising=target>y[0]
    ix=np.flatnonzero(y>=target if rising else y<=target)
    if not len(ix)or ix[0]==0:raise ValueError("Missing threshold crossing")
    i=ix[0];cross=float(t[i-1]+(t[i]-t[i-1])*(target-y[i-1])/(y[i]-y[i-1]))
    return {"cross_s":cross,"trace_points":len(a),"trace_sha256":sha256(a.astype("<f8").tobytes()).hexdigest()}

def run(mode,pot,rail,wrong=False):
    d,i,t=deck(mode,pot,rail,wrong);req={"deck":d,"initial":i,"target":t,"end_s":ideal(mode,pot)*3.}
    p=subprocess.run([sys.executable,"-m","scripts.check_len_noise_sh_timer_rc","--worker"],input=json.dumps(req),capture_output=True,text=True,cwd=ROOT,check=True,timeout=30)
    return json.loads(p.stdout)

def measure(directory):
    source=audit(directory);rows=[]
    cases=[*itertools.product(("charge","discharge"),POTS,RAILS),*(("monostable",None,v)for v in RAILS)]
    for mode,pot,rail in cases:
        o=run(mode,pot,rail);ref=ideal(mode,pot)
        e=abs(o["cross_s"]-ref)/ref
        rows.append({"mode":mode,"conditional_clock_fixed_resistance_ohm":pot,"forced_rail_V":rail,
                     "actual_crossing_s":o["cross_s"],"independent_crossing_s":ref,"relative_error":e,"pass":e<=LIMIT,
                     "trace_points":o["trace_points"],"trace_sha256":o["trace_sha256"]})
    wrong=run("discharge",0,12,True)
    neg=abs(wrong["cross_s"]-ideal("discharge",0))
    if neg<=LIMIT*ideal("discharge",0)or not all(r["pass"]for r in rows):raise ValueError("Conditional timing comparison or wrong resistor failed")
    return {"scope":"conditional_original_timer_RC_phases_fixed_ideal_thresholds_no_timer_device",
            "source_partition_witnesses":source,"manufacturer_datasheet_URL":URL,"datasheet_revision":"FN2867 Rev.10.01 2020-03-05",
            "manufacturer_web_documentation_observed":True,"direct_pdf_download_HTTP_status":403,"exact_datasheet_byte_hash_available":False,
            "conditional_ideal_thresholds_supply_fraction":[1/3,2/3],"relative_limit":LIMIT,"rows":rows,
            "observations":len(rows),"passes":sum(r["pass"]for r in rows),"double_R20_discharge_time_difference_s":neg,
            "actual_timer_device_and_switching_qualified":False,"actual_pot_angle_qualified":False,
            "external_mating_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path);p.add_argument("--worker",action="store_true");a=p.parse_args()
    if a.worker:print(json.dumps(worker(json.load(sys.stdin)),allow_nan=False))
    elif a.directory:print(json.dumps(measure(a.directory),sort_keys=True,separators=(",",":"),allow_nan=False))
    else:p.error("Require exact original directory")
