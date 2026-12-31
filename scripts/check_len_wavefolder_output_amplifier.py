"""Exact isolated TL072 output stage, coupling capacitor and explicit load boundary."""
import argparse,itertools,json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_wavefolder_topology import measure as topology
from scripts.check_len_adder_signal_reference import model_bytes,TL072_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.spice_decks import ac_responses
FREQS=(20,125,1000,5000,10000,20000,40000)
SOURCES=(0,1000)
LOADS=(None,10000,100000,1000000)
LIMITS=(.001,.05)
def audit(ledger):
    p={v["ref"]:v for v in ledger}
    for ch,ri,rf,rs,cap,load,plus,minus,out in ((1,12,13,14,3,15,"5","6","7"),(2,27,28,29,4,30,"3","2","1")):
        u=p["U2"];m=u["contacts"][minus];o=u["contacts"][out];pre=f"Net-(C{cap}-Pad1)"
        if u["manufacturer_part"]!="TL072BCP" or u["contacts"][plus]!="GND" or p[f"R{ri}"]["value"]!="10K" or p[f"R{ri}"]["contacts"]["2"]!=m or p[f"R{rf}"]["value"]!="200K" or p[f"R{rf}"]["contacts"]!={"1":m,"2":o} or p[f"R{rs}"]["value"]!="1K" or p[f"R{rs}"]["contacts"]!={"1":o,"2":pre} or p[f"C{cap}"]["value"]!="10U" or p[f"C{cap}"]["contacts"]!={"1":pre,"2":f"OUT-{ch}"} or p[f"R{load}"]["value"]!="100K" or p[f"R{load}"]["contacts"]!={"1":f"OUT-{ch}","2":"GND"}:raise ValueError("Exact output stage differs.")
def deck(model,source,load,rail):
    if source not in SOURCES or load not in LOADS or rail not in (12,15):raise ValueError("Unknown explicit bench boundary.")
    rows=[".netlist",("Vinput in 0 AC 1" if source==0 else "Vinput ext 0 AC 1")]
    # ac_responses already injects VIN at node in; use dedicated node x to avoid duplicate injection.
    rows[1]="Vinput col 0 AC 1" if source==0 else "Vinput ext 0 AC 1"
    if source:rows.append(f"RS ext col {source}")
    rows += ["RI col minus 10k","RF minus amp 200k","RO amp precap 1k","CO precap out 10u","RB out 0 100k",f"VP vp 0 {rail}",f"VN vn 0 {-rail}"]
    if load is not None:rows.append(f"RL out 0 {load}")
    if model is None:rows.append("EA amp 0 0 minus 1e9")
    else:rows.extend(("Xamp 0 minus vp vn amp TL072",model.strip()))
    return "\n".join(rows+[".end",""])
def ideal(source,load,hz):
    effective=100000 if load is None else 1/(1/100000+1/load)
    raw=-200000/(10000+source)
    output=raw*effective/(1000+effective+1/(2j*np.pi*hz*10e-6))
    return (raw,output)
def verdict(z,target):
    ratio=z/target;db=float(abs(20*np.log10(abs(ratio))));deg=float(abs(np.angle(ratio,deg=True)))
    return {"db":db,"deg":deg,"pass":db<=LIMITS[0] and deg<=LIMITS[1]}
def measure(directory,model_path):
    audit(topology(directory)["ledger"]);original=model_bytes(model_path,TL072_SHA)
    try:
        ac_responses({"original":deck(original,1000,100000,12)},(1000,),probes=("amp","out"))
        original_status="observed_not_independently_qualified"
    except ValueError:original_status="original_execution_refused"
    model=translate_linear_poly(original);cases=list(itertools.product((1,2),SOURCES,LOADS,(12,15)))
    a=ac_responses({str(i):deck(model,s,l,r) for i,(_,s,l,r) in enumerate(cases)},FREQS,probes=("amp","out"))
    b=ac_responses({str(i):deck(None,s,l,r) for i,(_,s,l,r) in enumerate(cases)},FREQS,probes=("amp","out"))
    rows=[]
    for i,(ch,source,load,rail) in enumerate(cases):
        v=np.asarray(a[str(i)]);control=np.asarray(b[str(i)]);target=np.asarray([ideal(source,load,hz) for hz in FREQS])
        err=float(np.max(abs(control-target)))
        if err>1e-5:raise ValueError("Independent ideal stage differs.")
        for k,hz in enumerate(FREQS):
            for j,port in enumerate(("output_amplifier_raw","coupled_jack_observation")):
                z=v[k,j];t=target[k,j]
                rows.append({"channel":ch,"collector_bench_source_ohm":source,"explicit_external_load_ohm":load,"rail_v":rail,
                    "hz":hz,"port":port,"actual_complex_v":[float(z.real),float(z.imag)],"independent_ideal_complex_v":[float(t.real),float(t.imag)],
                    "ideal_control_max_error_v":err,**verdict(z,t)})
    return {"scope":"isolated_original_TL072_output_coupling_translated_signal_only","model_sha256":TL072_SHA,"original_attempt":original_status,
            "frequency_hz":FREQS,"limits_db_deg":LIMITS,"rows":rows,"actual_BJT_collector_source_qualified":False,
            "actual_capacitor_ESR_qualified":False,"original_vendor_model_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);p.add_argument("--tl072",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.tl072),separators=(",",":"),allow_nan=False))
