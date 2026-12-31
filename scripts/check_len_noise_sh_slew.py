"""Conditional RV8 resistance slew output; not physical pot angle or S&H."""
import argparse,csv,io,itertools,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_noise_sh_intake import pinned,inventory
from scripts.check_len_noise_sh_wire_graph import measure as graph
from scripts.check_len_noise_sh_header_boundary import measure as header
from scripts.spice_decks import ac_responses
RESISTANCES=(0,10000,100000,1000000)
LOADS=(10000,100000,1000000)
FREQS=(.1,.15915494309189535,1,10,100,1000,20000,60000)
PROBES=("holdbuf","slew","out")
GAIN=1e9
LIMIT=1e-6

def audit(directory):
    files=pinned(directory);inv=inventory(files);g=graph(directory)["graph"]["pin_partitions"]
    values={r["reference"]:r["value"]for r in inv["rows"]}
    for ref,v in (("U4","TL074"),("RV8","1M"),("C18","1U"),("R18","1K")):
        if values[ref]!=v:raise ValueError("Original hold slew value differs")
    bom=next(x for x in csv.DictReader(io.StringIO(files["Noise-SH-BOM.csv"].decode()))if x["Ref"]=="RV8")
    if bom["Value"]!="1M"or bom["Value2"]!="LOG":raise ValueError("Original pot value/taper differs")
    ids={}
    for i,p in enumerate(g):
        for r in p["pins"]:
            k=r["reference"]+"."+r["pin"]
            if k in ids and ids[k]!=i:raise ValueError("Repeated source pin conflict")
            ids[k]=i
    groups=(("U4.12","Q3.2","C15.1"),("U4.13","U4.14","J10.18"),
            ("U4.5","C18.2","J10.16","J10.17"),("U4.6","U4.7","R18.2"),("R18.1","J10.10"),
            ("RV8.1","J9.18"),("RV8.2","J9.17"),("RV8.3","J9.16"))
    if any(len({ids[x]for x in group})!=1 for group in groups)or len({ids[group[0]]for group in groups})!=len(groups):
        raise ValueError("Original slew pin partition differs")
    control=[x for x in header(directory)["conditional_mapping"]["control_pot_roles"]if x["pot"]=="RV8"]
    if [x["conditional_back_labels"]for x in control]!=[["RV-SLEW-1"],["RV-SLEW-2"],["RV-SLEW-2"]]:
        raise ValueError("Conditional header mapping differs")
    return [list(x)for x in groups]

def lines(r,load,wrong=False):
    return ["Vdrive drive 0 AC 1",f"Rpot holdbuf slew {r}" if r else "Vshort holdbuf slew 0",
            f"C18 slew 0 {'2u'if wrong else '1u'}","R18 ampout out 1k",f"Rload out 0 {load}"]

def deck(r,load,wrong=False):
    return "\n".join([".netlist",*lines(r,load,wrong),
        f"Ehold holdbuf 0 drive holdbuf {GAIN:.17g}",f"Eout ampout 0 slew ampout {GAIN:.17g}",".end",""])

def reference(r,load,f):
    h=1/(1+2j*np.pi*f*r*1e-6)
    return np.asarray((1.,h,h*load/(load+1000)))

def measure(directory):
    source=audit(directory);cases=list(itertools.product(RESISTANCES,LOADS))
    observations=ac_responses({str(i):deck(*c)for i,c in enumerate(cases)},FREQS,probes=PROBES)
    rows=[]
    for i,(r,l) in enumerate(cases):
        for f,obs in zip(FREQS,observations[str(i)]):
            for node,z,w in zip(PROBES,obs,reference(r,l,f)):
                err=float(abs(z-w));rows.append({"fixed_resistance_ohm":r,"load_ohm":l,"frequency_hz":f,"node":node,
                    "actual_complex":[z.real,z.imag],"ideal_complex":[float(w.real),float(w.imag)],"absolute_error":err,"pass":err<=LIMIT})
    wrong=ac_responses({"wrong":deck(1000000,100000,True)},(.15915494309189535,),probes=PROBES)["wrong"][0]
    neg=float(abs(wrong[1]-reference(1000000,100000,.15915494309189535)[1]))
    if neg<=LIMIT or not all(x["pass"]for x in rows):raise ValueError("Slew comparison or mutant control failed")
    return {"scope":"conditional_fixed_resistance_hold_slew_linear_transfer","source_partition_witnesses":source,
            "conditional_same_number_header_mapping":True,"BOM_pot_taper":"LOG","ideal_amp_gain":GAIN,
            "fixed_resistances_ohm":RESISTANCES,"physical_angle_mapping_qualified":False,"actual_pot_end_resistance_qualified":False,
            "limit":LIMIT,"rows":rows,"observations":len(rows),"passes":sum(x["pass"]for x in rows),
            "wrong_double_C18_difference":neg,"actual_JFET_sample_hold_qualified":False,
            "external_mating_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory),sort_keys=True,separators=(",",":"),allow_nan=False))
