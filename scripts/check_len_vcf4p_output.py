"""Actual isolated SSI2140 VCF-4P TL072 output amplifier; forced chip output."""
import argparse,json,sys,subprocess
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_vcf4p_topology import measure as topology
from scripts.check_len_adder_signal_reference import model_bytes,TL072_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.spice_decks import ac_responses
from circuit2dsp.spice_runtime import load_spice
LOADS=(10000,100000,1000000)
FREQS=(20,100,440,1000,2000,5000,10000,20000,40000,60000)
DC_LIMIT=.01
AC_LIMIT=(.1,2.)


def deck(model,load,wrong=False):
    return "\n".join([".netlist","Vdrive inp 0 DC 0 AC 1","R23 minus 0 30k",
                      f"R24 amp minus {100000 if wrong else 160000}","Vplus vp 0 12","Vminus vn 0 -12",
                      "Xoutput inp minus vp vn amp TL072","R25 amp output 1k",f"Rload output 0 {load}",
                      model.strip(),".end",""])


def target(load):
    return (1+160000/30000)*load/(load+1000)


def dc_worker(source):
    lib=load_spice();lib.ngSpice_Init(*([None]*7))
    def cmd(s):
        if lib.ngSpice_Command(s.encode()):raise RuntimeError("DC sweep refused.")
    with TemporaryDirectory() as tmp:
        p=Path(tmp);(p/"dc.cir").write_text(source.replace(".netlist","Isolated VCF output DC",1));out=p/"out.txt"
        cmd(f"source {p/'dc.cir'}");cmd("set numdgt=16");cmd("unset wr_singlescale")
        cmd("dc vdrive -1 1 .02");cmd(f"wrdata {out} v(inp) v(output)")
        data=np.loadtxt(out)
    if data.shape!=(101,4) or not np.isfinite(data).all() or not np.allclose(data[:,::2],data[:,0,None],atol=1e-12,rtol=0):
        raise ValueError("Incomplete DC observation grid.")
    return {"values":data[:,1::2].tolist(),"trace_sha256":sha256(data.astype("<f8").tobytes()).hexdigest()}


def dc_run(source):
    q=subprocess.run([sys.executable,"-m","scripts.check_len_vcf4p_output","--worker"],input=json.dumps(source),text=True,capture_output=True,cwd=ROOT,check=True,timeout=45)
    return json.loads(q.stdout)


def measure(directory,model_path):
    topology(directory)
    original=model_bytes(model_path,TL072_SHA)
    try:
        ac_responses({"original":deck(original,100000)},(1000,),probes=("output",))
        native="observed_not_independently_qualified"
    except ValueError:native="original_execution_refused"
    model=translate_linear_poly(original);dc=[]
    for load in LOADS:
        r=dc_run(deck(model,load));a=np.asarray(r["values"]);want=target(load)*np.linspace(-1,1,101)
        if not np.allclose(a[:,0],np.linspace(-1,1,101),rtol=0,atol=1e-12):raise ValueError("Incorrect forced input grid.")
        error=abs(a[:,1]-want);dc.append({"load_ohm":load,"points":len(a),"max_error_V":float(max(error)),"trace_sha256":r["trace_sha256"],
            "nonincreasing_steps":int(sum(np.diff(a[:,1])<=0)),"pass":bool(max(error)<=DC_LIMIT and np.all(np.diff(a[:,1])>0))})
    mutant=np.asarray(dc_run(deck(model,10000,wrong=True))["values"])
    wrong=float(max(abs(mutant[:,1]-target(10000)*mutant[:,0])))
    if wrong<=DC_LIMIT:raise ValueError("Wrong output feedback escaped check.")
    actual=ac_responses({str(l):deck(model,l) for l in LOADS},FREQS,probes=("output",));ac=[]
    for load in LOADS:
        for f,(z,) in zip(FREQS,actual[str(load)]):
            ratio=z/target(load);db=float(abs(20*np.log10(abs(ratio))));deg=float(abs(np.angle(ratio,deg=True)))
            ac.append({"load_ohm":load,"frequency_hz":f,"actual_complex":[float(z.real),float(z.imag)],"target_gain":target(load),
                       "gain_error_db":db,"phase_error_deg":deg,"pass":db<=AC_LIMIT[0] and deg<=AC_LIMIT[1]})
    return {"scope":"actual_translated_TL072_VCF4P_output_only_forced_port_DC_AC","model_sha256":TL072_SHA,"original_attempt":native,
            "rail_v":12,"forced_chip_output_V_range":[-1,1],"dc_limit_v":DC_LIMIT,"ac_limits_db_deg":AC_LIMIT,
            "dc_rows":dc,"dc_observations":sum(x["points"] for x in dc),"dc_cases_passed":sum(x["pass"] for x in dc),
            "wrong_feedback_negative_control_max_error_V":wrong,"ac_rows":ac,"ac_observations":len(ac),"ac_passes":sum(x["pass"] for x in ac),
            "SSI2140_output_qualified":False,"actual_input_buffer_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path);p.add_argument("--tl072",type=Path);p.add_argument("--worker",action="store_true");a=p.parse_args()
    if a.worker:print(json.dumps(dc_worker(json.load(sys.stdin)),allow_nan=False))
    elif a.directory and a.tl072:print(json.dumps(measure(a.directory,a.tl072),sort_keys=True,separators=(",",":"),allow_nan=False))
    else:p.error("Require pinned source and exact TL072 macro")
