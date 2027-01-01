"""Original visible panel CV currents into explicitly imposed virtual summing nodes."""
import argparse,itertools,json,subprocess,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_super_svfs_visual_boundary import measure as visual
from scripts import check_len_lfo_analog_threshold as worker
PROBES=("cvw","freqw","i(vplusport)","i(vminusport)")
FRACTIONS=(0.,.5,1.)
STIMULI=((0.,0.),(5.,0.),(-5.,0.),(0.,5.),(0.,-5.),(5.,-5.),(-5.,5.))
LIMIT=1e-10

def r(name,a,b,value):
    return f"R{name} {a} {b} {value:.17g}"if value else f"Vshort{name} {a} {b} 0"

def deck(direct,atten,f_cv,f_freq,wrong=False):
    return ["Original visible SVFs CV panel boundary",f"Vdirect direct 0 {direct}",f"Vatten atten 0 {atten}","Vref ref 0 -10",
            "Vplusport plusport 0 0","Vminusport minusport 0 0","Rdirect1 direct directmid 1k",
            f"Rdirect2 directmid plusport {'75k'if wrong else '150k'}","Ratten atten cvw 51k",
            r("cvtop","minusport","cvw",(1-f_cv)*100000),r("cvbottom","cvw","plusport",f_cv*100000),
            r("freqtop","0","freqw",f_freq*100000),r("freqbottom","freqw","freqbottom",(1-f_freq)*100000),
            "Rref freqbottom ref 1k","Roffset freqw plusport 75k",".op",".end"]

def reference(direct,atten,f_cv,f_freq):
    rpar=100000*f_cv*(1-f_cv);i=atten/(51000+rpar);w=i*rpar
    top=f_freq*100000;bottom=(1-f_freq)*100000+1000
    vth=-10*top/(top+bottom);rth=top*bottom/(top+bottom)
    offset=vth/(75000+rth);fw=offset*75000
    ip=direct/151000+(1-f_cv)*i+offset;im=f_cv*i
    return (w,fw,ip,im)

def run(lines):
    p=subprocess.run([sys.executable,"-m","scripts.check_super_svfs_panel_cv","--worker"],input=json.dumps(lines),text=True,capture_output=True,cwd=ROOT,check=True,timeout=30)
    return json.loads(p.stdout)

def measure(directory):
    visual(directory);rows=[]
    for (d,a),fc,ff in itertools.product(STIMULI,FRACTIONS,FRACTIONS):
        o=run(deck(d,a,fc,ff));want=reference(d,a,fc,ff);err=float(max(abs(np.asarray(o["values"])-want)))
        rows.append({"forced_direct_and_attenuated_CV_V":[d,a],"conditional_CV_and_FREQ_electrical_fraction":[fc,ff],
                     "actual":o["values"],"independent":want,"max_error":err,"pass":err<=LIMIT})
    c=(5.,0.,.5,0.);wrong=run(deck(*c,wrong=True));neg=float(max(abs(np.asarray(wrong["values"])-reference(*c))))
    if neg<=LIMIT:raise ValueError("Wrong original direct CV resistor escaped")
    return {"scope":"visible_original_SVFs_panel_CV_and_offset_passive_current_boundary",
            "probes":PROBES,"limit":LIMIT,"rows":rows,"cases":len(rows),"passes":sum(v["pass"]for v in rows),
            "conditional_pot_total_ohm_from_repeated_BOM_value_not_native_mapping":100000,
            "forced_reference_V":-10,"wrong_direct_CV_resistor_error_A":neg,
            "actual_LM4040_reference_pot_angle_and_summing_node_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path);p.add_argument("--worker",action="store_true");a=p.parse_args()
    if a.worker:worker.PROBES=PROBES;print(json.dumps(worker.worker(json.load(sys.stdin)),allow_nan=False))
    elif a.directory:print(json.dumps(measure(a.directory),sort_keys=True,separators=(",",":"),allow_nan=False))
    else:p.error("Require original source")
