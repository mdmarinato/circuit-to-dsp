"""Translated TL074-family loop with explicit ideal V2164 and guard separation."""
import argparse,itertools,json,subprocess,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_super_svfs_fixed_ideal_loop import deck,reference,coefficients,GAINS_DB,FRACTIONS,FREQS,PROBES
from scripts.check_super_svfs_visual_boundary import measure as visual
from scripts.check_len_adder_signal_reference import model_bytes,TL074_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts import check_len_lfo_analog_threshold as worker
from scripts.spice_decks import ac_responses
DC_PROBES=("hp","bp","lp","bpminus","lpminus")
AC_PROBES=(*PROBES,"bpminus","lpminus")
DB_LIMIT=.1
PHASE_LIMIT=2.
AMPLITUDE=.01
LINEAR_BOUND=8.
COMPLIANCE=.1

def translated_deck(model,db,f):
    text=deck(db,f)
    replacements={
        "Epre pre 0 0 preminus 1e9":"Xpre 0 preminus vp vn pre TL074",
        "Ehp hp 0 hpplus hpminus 1e9":"Xhp hpplus hpminus vp vn hp TL074",
        "Ebp bp 0 0 bpminus 1e9":"Xbp 0 bpminus vp vn bp TL074",
        "Elp lp 0 0 lpminus 1e9":"Xlp 0 lpminus vp vn lp TL074"}
    for a,b in replacements.items():
        if text.count(a)!=1:raise ValueError("Prior ideal source loop changed")
        text=text.replace(a,b,1)
    return text.replace(".end\n","Vplus vp 0 12\nVminus vn 0 -12\n"+model.strip()+"\n.end\n")

def dc_run(text):
    lines=["Original SVFs conditional translated loop"]+text.replace("Vdrive drive 0 AC 1","Vdrive drive 0 0").splitlines()[1:-1]+[".op",".end"]
    p=subprocess.run([sys.executable,"-m","scripts.check_super_svfs_fixed_translated_loop","--worker"],input=json.dumps(lines),text=True,capture_output=True,cwd=ROOT,timeout=30)
    if p.returncode:return {"status":"solver_refused"}
    return {"status":"observed",**json.loads(p.stdout)}

def measure(directory,tl074):
    visual(directory);model=translate_linear_poly(model_bytes(tl074,TL074_SHA));rows=[]
    for db,f in itertools.product(GAINS_DB,FRACTIONS):
        _,_,_,_,poly=coefficients(db,f);ideal_stable=bool(np.all(np.roots(poly).real<0));d=translated_deck(model,db,f);dc=dc_run(d)
        dc_ok=dc["status"]=="observed"and max(abs(x)for x in dc["values"][:3])<=LINEAR_BOUND and max(abs(x)for x in dc["values"][3:])<=COMPLIANCE
        observations=[];solver="not_run"
        if dc_ok and ideal_stable:
            try:out=ac_responses({"case":d},FREQS,probes=AC_PROBES)["case"]
            except ValueError:solver="refused"
            else:
                solver="observed"
                for hz,obs in zip(FREQS,out):
                    want=reference(db,f,hz)
                    for j,(z,w)in enumerate(zip(obs[:6],want)):
                        ratio=z/w;g=float(abs(20*np.log10(abs(ratio))));phase=float(abs(np.angle(ratio,deg=True)))
                        clip=any(abs(dc["values"][k])+AMPLITUDE*abs(obs[k])>LINEAR_BOUND for k in range(3))
                        compliance=any(abs(dc["values"][3+k])+AMPLITUDE*abs(obs[6+k])>COMPLIANCE for k in range(2))
                        observations.append({"frequency_hz":hz,"node":PROBES[j],"actual_complex":[z.real,z.imag],
                            "independent_complex":[w.real,w.imag],"error_db":g,"error_deg":phase,"linear_interval_exceeded":clip,
                            "VCA_output_compliance_exceeded":compliance,"pass":g<=DB_LIMIT and phase<=PHASE_LIMIT and not clip and not compliance})
        rows.append({"forced_nominal_gain_db":db,"conditional_RES_electrical_fraction":f,"prior_ideal_stable":ideal_stable,
                     "dc":dc,"dc_linear_and_compliance_guard":dc_ok,"AC_solver":solver,"observations":observations,
                     "whole_conditional_case_pass":ideal_stable and dc_ok and len(observations)==len(FREQS)*len(PROBES)and all(v["pass"]for v in observations)})
    return {"scope":"conditional_visible_SVFs_A_translated_TL074_family_with_ideal_VCA_and_open_zener_model",
            "model_sha256":TL074_SHA,"gain_limit_db":DB_LIMIT,"phase_limit_deg":PHASE_LIMIT,
            "explicit_small_signal_amplitude_V":AMPLITUDE,"linear_interval_abs_V":LINEAR_BOUND,"VCA_output_compliance_abs_V":COMPLIANCE,
            "rows":rows,"cases":len(rows),"case_passes":sum(v["whole_conditional_case_pass"]for v in rows),
            "observations":sum(len(v["observations"])for v in rows),"passes":sum(o["pass"]for v in rows for o in v["observations"]),
            "actual_V2164_current_gain_law_zener_and_installed_TL074PW_qualified":False,
            "actual_closed_loop_stability_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path);p.add_argument("--tl074",type=Path);p.add_argument("--worker",action="store_true");a=p.parse_args()
    if a.worker:worker.PROBES=DC_PROBES;print(json.dumps(worker.worker(json.load(sys.stdin)),allow_nan=False))
    elif a.directory and a.tl074:print(json.dumps(measure(a.directory,a.tl074),sort_keys=True,separators=(",",":"),allow_nan=False))
    else:p.error("Require exact source and vendor model")
