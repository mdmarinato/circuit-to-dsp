"""Exact 4.7 kΩ reference feeds and two loaded offset pots, diagnostic only.

Use the separately normalized fixed-25 C reference macro, never the original
vendor claim. The wipers see the actual 200 kΩ summing resistors to an ideal
virtual ground. No input-normal load or active TL074 stage in this test.
Retain prior failing TOL corners and measured KCL rather than inferring
reference regulation.
"""
import argparse
import itertools
import json
from pathlib import Path
import subprocess
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_attenuverter_reference import vendor_assets,board_evidence
from scripts.check_len_attenuverter_reference_fixed_temp import normalize
from scripts.check_len_attenuverter_topology import measure as source_review
from scripts.check_len_attenuverter_intake import pinned
from scripts.check_len_attenuverter_ideal_signal import audit

OFFSETS=((.1,.9),(.25,.5),(.5,.5),(.9,.1))
RAILS=(12,15)
CORNERS=(-1,0,1)
PROBES=("refp","refn","off1","off2","vmeasp#branch","vmeasn#branch")
KCL_LIMIT_A=1e-9
WORKER_TIMEOUT_S=5


def deck(model,rail,q,tol):
    if rail not in RAILS or tuple(q) not in OFFSETS or type(tol) is not int or tol not in CORNERS:
        raise ValueError("Reviewed reference bench boundary required.")
    rows=["Attenuverter reference loading diagnostic",f"VP supplyp 0 {rail}",f"VN supplyn 0 {-rail}",
          "R1 supplyp refp 4.7k","R2 supplyn refn 4.7k",
          "VMEASP refp cathp 0","VMEASN 0 cathn 0",
          f"XU3 cathp 0 LM4040_NB5P0 PARAMS: TOL={tol}",f"XU4 cathn refn LM4040_NB5P0 PARAMS: TOL={tol}"]
    for k,frac in enumerate(q,1):
        rows.extend((f"RVT{k} refp off{k} {100000*(1-frac):.17g}",
                     f"RVB{k} off{k} refn {100000*frac:.17g}",f"RLOAD{k} off{k} 0 200k"))
    return [*rows,*model.strip().splitlines(),".temp 25",".op",".end"]


def observe(lines):
    try:
        r=subprocess.run([sys.executable,"-m","scripts.check_len_attenuverter_reference_loaded","--worker"],
                         input=json.dumps(lines),text=True,capture_output=True,cwd=ROOT,check=True,timeout=WORKER_TIMEOUT_S)
        return json.loads(r.stdout)
    except subprocess.TimeoutExpired:
        return {"status":"refused","reason":"isolated operating point timeout","timeout_s":WORKER_TIMEOUT_S}
    except (ValueError,subprocess.SubprocessError) as e:
        detail=getattr(e,"stderr","") or str(e)
        if isinstance(detail,bytes):detail=detail.decode(errors="replace")
        return {"status":"refused","reason":"isolated operating point refused","diagnostics":[detail[-400:]]}


def kcl(rail,q,v):
    vp=v["refp"];vn=v["refn"];ip=v["vmeasp#branch"];ineg=v["vmeasn#branch"]
    it=[];ib=[];iw=[]
    for k,frac in enumerate(q,1):
        off=v[f"off{k}"]
        it.append((vp-off)/(100000*(1-frac)))
        ib.append((off-vn)/(100000*frac))
        iw.append(off/200000)
    errors=[(rail-vp)/4700-ip-sum(it),(vn+rail)/4700-ineg-sum(ib),
            *(a-b-c for a,b,c in zip(it,ib,iw))]
    return max(abs(x) for x in errors)


def measure(directory,pdf,archive):
    source=source_review(directory);audit(source["ledger"])
    board_evidence(pinned(directory)["Attenuverter.kicad_pcb"],source["ledger"])
    model=vendor_assets(pdf,archive)
    rows=[]
    for rail,q,tol in itertools.product(RAILS,OFFSETS,CORNERS):
        result=observe(deck(normalize(model,tol),rail,q,tol))
        row={"rail_v":rail,"offset_fraction":q,"model_TOL":tol,"observation":result,
             "prior_initial_corner_consistent":tol!=-1,"diagnostic_consistent":False}
        if result["status"]=="observed":
            v=result["values"];err=kcl(rail,q,v);ip=v["vmeasp#branch"];ineg=v["vmeasn#branch"]
            in_current=all(100e-6<=x<=.003 for x in (ip,ineg))
            # Conservative screen using the tabulated initial ±10 mV plus
            # the maximum 1 mV (to 1 mA) and 8 mV (above 1 mA) pulse limits.
            # This is a DC diagnostic screen, not an identical test condition.
            voltage=max(abs(v["refp"]-5),abs(v["refn"]+5))<=.019
            row.update(max_KCL_error_a=err,within_prior_sampled_current_range=in_current,
                       within_conservative_datasheet_diagnostic_voltage=voltage,
                       diagnostic_consistent=err<=KCL_LIMIT_A and in_current and voltage and tol!=-1)
        rows.append(row)
    return {"scope":"fixed_temp_normalized_reference_offset_load_only","rail_v":RAILS,"offset_resistance_fractions":OFFSETS,
            "series_resistor_ohm":4700,"offset_pot_ohm":100000,"ideal_summing_resistor_ohm":200000,
            "worker_timeout_s":WORKER_TIMEOUT_S,"cases":len(rows),"observed":sum(v["observation"]["status"]=="observed" for v in rows),
            "diagnostic_consistent":sum(v["diagnostic_consistent"] for v in rows),"results":rows,
            "input_normal_load_included":False,"actual_TL074_qualified":False,
            "original_vendor_model_qualified":False,"actual_reference_in_circuit_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path)
    p.add_argument("--pdf",type=Path);p.add_argument("--archive",type=Path);p.add_argument("--worker",action="store_true")
    a=p.parse_args()
    if a.worker:
        import scripts.check_len_attenuverter_reference as common
        common.PROBES=PROBES
        print(json.dumps(common.worker(json.load(sys.stdin),False),allow_nan=False))
    else:
        if not a.directory or not a.pdf or not a.archive:p.error("Require exact source and model assets.")
        print(json.dumps(measure(a.directory,a.pdf,a.archive),indent=2,allow_nan=False))
