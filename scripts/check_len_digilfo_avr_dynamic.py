"""Actual dynamic ADC/range/wave transitions with independent integer oracle."""
import argparse,json,subprocess,sys
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_digilfo_avr_frames import ELF_SHA,SIM_REV,LIB_SHA,parse,summary
from scripts.check_len_digilfo_avr_words import increment_for_cv,compare
from scripts.check_len_digilfo_intake import pinned
from scripts.check_len_digilfo_table_generator import parse as tables
SCHEDULE=(500000,1000000,1500000,2000000,2800000,3600000,4400000)
END=5200000
SETTLE=50000

def cv_code(ext,knob,pins,wrong=False):
    bonus=0 if not pins&(1<<4)else (410 if not pins&(1<<5)else 205)
    return min(1227,ext+(knob if wrong else knob*8//10)+bonus)

def analyze(raw,sine,freq):
    frames,_,_=parse(raw);oracle=compare(frames,sine,freq);timing=summary(raw)
    rows=[x.split(",")for x in raw.decode().splitlines()]
    drives=[tuple(map(int,x[1:]))for x in rows if x[0]=="control_drive"]
    adc=[tuple(map(int,x[1:]))for x in rows if x[0]=="adc_read"]
    if len(drives)!=len(SCHEDULE)or any(t-at not in(0,1,2,3,4)or i!=j for j,((t,i,_,_,_),at)in enumerate(zip(drives,SCHEDULE))):
        raise ValueError("Original dynamic event ordering differs")
    windows=[(0,-1,500,1000,96),*drives];results=[];wrong_count=0
    for i,(t,n,ext,knob,pins)in enumerate(windows):
        end=windows[i+1][0]if i+1<len(windows)else END
        stable=[x for x in frames if t+SETTLE<=x["entry_cycle"]<end]
        if not stable:raise ValueError("Empty stable dynamic observation window")
        actual=[{v for c,ch,v in adc if t+SETTLE<=c<end and ch==a}for a in (0,1)]
        expected=[ext*1023//5000,knob*1023//5000]
        if actual!=[{expected[0]},{expected[1]}]:raise ValueError("Actual ADC code differs from declared forced voltage")
        code=cv_code(*expected,pins);inc=increment_for_cv(code,freq)
        if any(x["entry"]["last_cv"]!=code or x["entry"]["increment"]!=inc for x in stable):raise ValueError("Actual stable control frequency map differs")
        wrong=cv_code(*expected,pins,True);wrong_count+=len(stable)if wrong!=code else 0
        results.append({"window":n,"actual_drive_cycle":t,"forced_ADC_mV":[ext,knob],"actual_ADC_codes":expected,
                        "forced_D_range_wave_pin_bits":pins,"independent_CV_code":code,"independent_phase_increment":inc,
                        "actual_stable_frames_matching_code_and_increment":len(stable),"incorrect_full_scale_knob_CV_code":wrong})
    switches=[]
    for t,i,_,_,pins in drives:
        if i not in (1,4):continue
        want=1 if pins&(1<<6)else 0
        first=next(x["entry_cycle"]for x in frames if x["entry_cycle"]>=t and x["entry"]["sine"]==want)
        if not 0<=first-t<=52*16000:raise ValueError("Observed waveform switch detection beyond declared task interval")
        switches.append({"event":i,"actual_drive_cycle":t,"first_observed_mode_frame_cycle":first,"latency_cycles":first-t,"mode":want})
    if not wrong_count or len(switches)!=2:raise ValueError("Dynamic control negative or switch windows missing")
    return {"oracle":oracle,"stable_control_windows":results,"wave_switch_observations":switches,
            "incorrect_knob_scale_stable_frame_difference_count":wrong_count,"pending_latency_cycles_min_max":timing["pending_latency_cycles_min_max"],
            "ISR_duration_cycles_min_max":timing["ISR_duration_cycles_min_max"],"latch_interval_cycles_min_max":timing["latch_interval_cycles_min_max"],
            "raw_trace_sha256":sha256(raw).hexdigest()}

def measure(directory,elf,simavr):
    files=pinned(directory);a=tables(files["firmware/DigiLFO/numtables.h"].decode());library=simavr/"simavr/obj-x86_64-linux-gnu/libsimavr.so.1"
    if sha256(elf.read_bytes()).hexdigest()!=ELF_SHA or sha256(library.read_bytes()).hexdigest()!=LIB_SHA:raise ValueError("Executable identity differs")
    if subprocess.check_output(["git","-C",str(simavr),"rev-parse","HEAD"]).decode().strip()!=SIM_REV or subprocess.check_output(["git","-C",str(simavr),"diff","HEAD","--stat"]):raise ValueError("Simulator source differs")
    with TemporaryDirectory()as tmp:
        exe=Path(tmp)/"probe"
        subprocess.run(["gcc","-O2","-I"+str(simavr/"simavr/sim"),str(ROOT/"scripts/len_digilfo_avr_dynamic_probe.c"),
                        "-L"+str(library.parent),"-Wl,-rpath,"+str(library.parent),"-lsimavr","-o",str(exe)],check=True,timeout=45)
        one,two=(subprocess.check_output([str(exe),str(elf)],timeout=60)for _ in range(2))
    if one!=two:raise ValueError("Dynamic trace repeat differs")
    result=analyze(one,a["SineTable"],a["FreqMapTable"])
    return {"scope":"actual_DigiLFO_AVR_dynamic_ADC_range_wave_control_and_three_DAC_words","exact_ELF_sha256":ELF_SHA,
            "simavr_revision":SIM_REV,"simavr_library_sha256":LIB_SHA,"repeated_actual_trace_exact":True,
            "declared_stable_window_wait_cycles":SETTLE,"observations":result,
            "actual_panel_CV_calibration_verified":False,"actual_physical_DAC_output_verified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);p.add_argument("--elf",type=Path,required=True);p.add_argument("--simavr",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.elf,a.simavr),sort_keys=True,separators=(",",":"),allow_nan=False))
