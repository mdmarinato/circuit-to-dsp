"""Conditional forced white/pink signal-path transfer, not noise generation."""
import argparse,itertools,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_noise_sh_intake import pinned,inventory
from scripts.check_len_noise_sh_wire_graph import measure as graph
from scripts.spice_decks import ac_responses

FREQS=(20,100,440,1000,1591.5494309189535,5000,10000,20000,40000,60000)
LOADS=(10000,100000,1000000)
PROBES=("ampa","white","pink")
GAIN=1e9
LIMIT=1e-6

def audit(directory):
    files=pinned(directory);inv=inventory(files);parts=graph(directory)["graph"]["pin_partitions"]
    values={r["reference"]:r["value"]for r in inv["rows"]}
    ids={}
    for i,p in enumerate(parts):
        for r in p["pins"]:
            key=r["reference"]+"."+r["pin"]
            if key in ids and ids[key]!=i:raise ValueError("Repeated package pin disagreement")
            ids[key]=i
    for ref,value in (("R10","15K"),("R14","100K"),("R16","10K"),("R17","10K"),("R27","3K9"),("C16","10N"),("C17","1N"),("U2","TL072")):
        if values.get(ref)!=value:raise ValueError("Source output-stage value differs")
    groups=(("R10.2","C14.1"),("R10.1","R14.2","U2.2"),
            ("U2.1","R14.1","R16.2","R27.2"),("U2.3","U2.5","C17.2"),
            ("R27.1","C17.1","J10.3"),("R16.1","R17.2","C16.2","U2.6"),
            ("R17.1","C16.1","U2.7","J10.1"))
    if any(len({ids[k]for k in g})!=1 for g in groups) or len({ids[g[0]]for g in groups})!=len(groups):
        raise ValueError("Original forced signal-path pin partition differs")
    return [list(g)for g in groups]

def passive_lines(white,pink,wrong=False):
    return ["Vdrive drive 0 AC 1","R10 drive minusone 15k","R14 ampa minusone 100k",
            "R27 ampa white 3.9k","C17 white 0 1n",f"Rwhite white 0 {white}",
            "R16 ampa minustwo 10k","R17 pink minustwo 10k",
            f"C16 pink minustwo {'20n' if wrong else '10n'}",f"Rpink pink 0 {pink}"]

def deck(white,pink,wrong=False):
    return "\n".join([".netlist",*passive_lines(white,pink,wrong),
                      f"Ea ampa 0 0 minusone {GAIN:.17g}",f"Eb pink 0 0 minustwo {GAIN:.17g}",".end",""])

def reference(white,pink,f):
    # Ideal feedback equations. Loads are explicit diagnostic boundaries;
    # ideal amp A and amp B have zero output impedance.
    s=2j*np.pi*f;a=-100000/15000
    return np.asarray((a,a/(1+3900/white+s*3900*1e-9),-a/(1+s*10000*10e-9)))

def measure(directory):
    source=audit(directory);cases=list(itertools.product(LOADS,repeat=2))
    results=ac_responses({str(i):deck(*z)for i,z in enumerate(cases)},FREQS,probes=PROBES);rows=[]
    for i,(white,pink) in enumerate(cases):
        for f,obs in zip(FREQS,results[str(i)]):
            want=reference(white,pink,f)
            for node,z,w in zip(PROBES,obs,want):
                e=float(abs(z-w));rows.append({"white_load_ohm":white,"pink_load_ohm":pink,"frequency_hz":f,"node":node,
                   "actual_complex":[z.real,z.imag],"ideal_complex":[float(w.real),float(w.imag)],"absolute_error":e,"pass":e<=LIMIT})
    wrong=ac_responses({"mutant":deck(100000,100000,True)},(1000,),probes=PROBES)["mutant"][0]
    neg=float(abs(wrong[2]-reference(100000,100000,1000)[2]))
    if neg<=LIMIT or not all(r["pass"]for r in rows):raise ValueError("Ideal forced transfer comparison or negative failed")
    return {"scope":"conditional_forced_noise_output_linear_transfer_only","literal_source_partition_witnesses":source,
            "ideal_opamp_diagnostic_open_loop_gain":GAIN,"limit":LIMIT,"rows":rows,"observations":len(rows),
            "passes":sum(x["pass"]for x in rows),"wrong_C16_times_two_difference":neg,
            "noise_source_dynamics_or_spectrum_qualified":False,"external_panel_routing_qualified":False,
            "actual_TL072_package_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory),sort_keys=True,separators=(",",":"),allow_nan=False))
