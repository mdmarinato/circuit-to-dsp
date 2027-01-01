"""Both visible CV conditioners and generic external clamps in one deck."""
import itertools
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc116_cv_control import ref as raw_ref
from scripts.check_bmc116_adc_clamps import ref as clamp_ref
from scripts.check_super_vcas_slider_cv import segment
from scripts.check_bmc054_level_dc import spice
LIMIT=1e-6
PAIRS=(((0.,0.,0.),(1.,0.,0.)),((.5,.5,-5.),(.25,.75,5.)),((1.,1.,8.),(0.,1.,-8.)),
       ((.25,1.,-5.),(.5,0.,0.)),((1.,.5,5.),(1.,1.,5.)),((.5,0.,0.),(.5,0.,0.)))
PROBES=tuple(n+t for n in ("r","f")for t in ("main","mod","plus","raw","adc"))
def reference(rail,r,pair,vf,rd):
    out=[]
    for f,g,cv in pair:
        w=raw_ref(rail,r,f,g,cv);out.extend([*w,clamp_ref(w[-1],vf,rd,0.)])
    return out
def deck(rail,r,pair,vf,rd):
    lines=["BMC116 joined two source CV conditioning paths",f"Vrail vn 0 {-rail}","V5 v5 0 5"]
    for n,(f,g,cv)in zip(("r","f"),pair):
        lines += [f"V{n}cv {n}cv 0 {cv}",
          segment(n+"mtop","vn",n+"main",100000*(1-f)),segment(n+"mbot",n+"main","0",100000*f),
          segment(n+"ctop",n+"cv",n+"mod",100000*(1-g)),segment(n+"cbot",n+"mod","0",100000*g),
          f"R{n}main {n}main {n}minus {r}",f"R{n}cv {n}mod {n}plus 100k",f"R{n}ref {n}plus 0 {r}",
          f"R{n}fb {n}raw {n}minus 100k",f"G{n}amp 0 {n}int {n}plus {n}minus 1",f"R{n}amp {n}int 0 1e9",f"E{n}raw {n}raw 0 {n}int 0 1",
          f"R{n}series {n}raw {n}adc 1k",f"B{n}high {n}adc v5 I=max((v({n}adc,v5)-{vf})/{rd},0)",
          f"B{n}low 0 {n}adc I=max((-v({n}adc)-{vf})/{rd},0)",f"C{n}adc {n}adc 0 10n"]
    return lines+[".op",".end"]
def measure():
    rows=[]
    for (rail,r),pair,(vf,rd)in itertools.product(((12.,220000.),(15.,270000.)),PAIRS,((.2,20.),(.35,100.))):
        w=reference(rail,r,pair,vf,rd);a=spice(deck(rail,r,pair,vf,rd),PROBES)
        err=max(abs(x-y)for x,y in zip(w,a));adcs=[w[4],w[9]];raws=[w[3],w[8]]
        rows.append({"forced_rail_v":rail,"variant_r_ohm":r,"repeat_and_frequency_control_values":pair,"generic_forward_v":vf,"generic_resistance_ohm":rd,
              "actual_v":a,"expected_v":w,"max_error_v":err,"numeric_pass":err<=LIMIT,
              "nominal_adc_refusals":sum(not 0<=x<=5 for x in adcs),
              "abs_voltage_refusals":sum(not -.3<=x<=5.3 for x in adcs),
              "raw_amp_rail_refusals":sum(abs(x)>=rail for x in raws)})
    return {"scope":"BMC116_joined_twin_CV_controls_generic_external_clamps_fixed_supply",
        "rows":rows,"passes":sum(q["numeric_pass"]for q in rows),"limit_v":LIMIT,
        "nominal_adc_refusals":sum(q["nominal_adc_refusals"]for q in rows),"abs_voltage_refusals":sum(q["abs_voltage_refusals"]for q in rows),
        "raw_amp_rail_refusals":sum(q["raw_amp_rail_refusals"]for q in rows),
        "actual_rail_loading_fitted_clamps_ADC_acquisition_and_firmware_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
