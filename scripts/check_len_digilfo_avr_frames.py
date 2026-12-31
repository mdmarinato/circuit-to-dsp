"""Actual original compiled DigiLFO three-word SPI/LDAC emulator capture."""
import argparse,json,subprocess,sys
from collections import Counter
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
ROOT=Path(__file__).resolve().parents[1]
ELF_SHA="8287028e388c9a8d9be6ff9315e88b0e723ff415aa33c4bf1183e6cb50dea8e5"
SIM_REV="f44723e8c42431136d5b4de81f789ded56d7e8fa"
LIB_SHA="5c21a8c63ca9ae2d40403db4dba4354edbab66fe74a3e59479974f9c2b29fa8f"
PATTERN=(("ldac",1),("cs1",0),("spi",None),("spi",None),("cs1",1),
         ("cs1",0),("spi",None),("spi",None),("cs1",1),("cs2",0),
         ("spi",None),("spi",None),("cs2",1),("ldac",0))

def parse(raw):
    pending=[];records=[];active=None;entry=None;exitram=None;registers=None;last=0
    for line in raw.decode().splitlines():
        f=line.split(",");name=f[0]
        if name=="registers":
            if registers is not None:raise ValueError("Duplicate registers")
            registers=tuple(map(int,f[1:]));continue
        if name not in {"ram","running","pending","spi","cs1","cs2","ldac"}:continue
        tick=int(f[1])
        if tick<last:raise ValueError("Nonmonotonic emulator events")
        last=tick
        if name=="ram":
            if len(f)!=9:raise ValueError("Incomplete actual RAM snapshot")
            value=int(f[2]);record=dict(zip(("phase","increment","sine","led","last_cv","counter"),map(int,f[3:])))
            if value==1:
                if active is not None or entry is not None:raise ValueError("Duplicate ISR entry RAM")
                entry=(tick,record)
            elif value==0:
                if active is None or exitram is not None:raise ValueError("Unpaired ISR exit RAM")
                exitram=(tick,record)
            else:raise ValueError("Unexpected RAM capture marker")
            continue
        _,_,v,port=f;v,port=int(v),int(port)
        if name=="pending"and v==1:pending.append(tick)
        elif name=="running":
            if v==1 and active is None and entry is not None and tick==entry[0]:
                active=[];exitram=None
            elif v==0 and active is not None and exitram is not None and tick==exitram[0]:
                if len(active)!=len(PATTERN)or any(n!=want or (expected is not None and value!=expected)for (n,value,_,_),(want,expected)in zip(active,PATTERN)):
                    raise ValueError("Wrong three-word DAC/LDAC event order")
                spi=[(val,p)for n,val,p,_ in active if n=="spi"]
                if [p&7 for _,p in spi]!=[5,5,5,5,3,3]or any(not 0<=v<=255 for v,_ in spi):raise ValueError("Wrong DAC select or latch inhibit during SPI")
                words=[(spi[i][0]<<8)|spi[i+1][0]for i in (0,2,4)]
                if [w&0xf000 for w in words]!=[0x1000,0x9000,0x1000]:raise ValueError("Wrong A/B channel command bits")
                records.append({"entry_cycle":entry[0],"exit_cycle":tick,"latch_cycle":active[-1][3],"entry":entry[1],"exit":exitram[1],"words":words})
                active=entry=exitram=None
            else:raise ValueError("Unpaired ISR event")
        elif name in {"spi","cs1","cs2","ldac"}and active is not None:
            active.append((name,v,port,tick))
        elif name=="spi":raise ValueError("SPI outside ISR")
    if active is not None or entry is not None or not records or registers is None or registers[1:]!=(80,1,0,9,799):raise ValueError("Incomplete capture or timer/SPI register mismatch")
    return records,pending,registers

def summary(raw):
    r,pending,registers=parse(raw);starts=[x["entry_cycle"]for x in r]
    startup=[v for v in pending if v<starts[0]];p=[v for v in pending if v>=starts[0]]
    if len(p)!=len(r):raise ValueError("ISR/pending event count differs")
    dt=[b-a for a,b in zip(p,p[1:])];lat=[b-a for a,b in zip(p,starts)]
    if not dt or not all(797<=i<=803 for i in dt)or abs((p[-1]-p[0])/len(dt)-800)>.01 or min(lat)<0:
        raise ValueError("Captured nominal Timer1 cadence differs")
    duration=[x["exit_cycle"]-x["entry_cycle"]for x in r]
    latch=[b["latch_cycle"]-a["latch_cycle"]for a,b in zip(r,r[1:])]
    return {"frames":len(r),"SPI_words":3*len(r),"SPI_bytes":6*len(r),
            "mode_frame_counts":dict(Counter(str(x["entry"]["sine"])for x in r)),
            "observed_increment_counts":dict(Counter(str(x["entry"]["increment"])for x in r)),
            "observed_CV_save_counts":dict(Counter(str(x["entry"]["last_cv"])for x in r)),
            "actual_startup_pending_cycles":startup,"actual_pending_interval_counts":dict(Counter(dt)),
            "pending_latency_cycles_min_max":[min(lat),max(lat)],"ISR_duration_cycles_min_max":[min(duration),max(duration)],
            "latch_interval_cycles_min_max":[min(latch),max(latch)],"nominal_800_cycle_deadline_met_for_all_ISR_durations":max(duration)<800,
            "exact_first_and_last_frames":[r[0],r[-1]],"registers":registers,
            "raw_trace_sha256":sha256(raw).hexdigest()}

def run(elf,simavr):
    library=simavr/"simavr/obj-x86_64-linux-gnu/libsimavr.so.1"
    if sha256(elf.read_bytes()).hexdigest()!=ELF_SHA or sha256(library.read_bytes()).hexdigest()!=LIB_SHA:raise ValueError("Exact original executable identity differs")
    if subprocess.check_output(["git","-C",str(simavr),"rev-parse","HEAD"]).decode().strip()!=SIM_REV or subprocess.check_output(["git","-C",str(simavr),"diff","HEAD","--stat"]):raise ValueError("Pinned simavr source differs")
    with TemporaryDirectory()as tmp:
        exe=Path(tmp)/"probe"
        subprocess.run(["gcc","-O2","-I"+str(simavr/"simavr/sim"),str(ROOT/"scripts/len_digilfo_avr_probe.c"),
                        "-L"+str(library.parent),"-Wl,-rpath,"+str(library.parent),"-lsimavr","-o",str(exe)],check=True,timeout=45)
        traces=[]
        for scenario in range(3):
            a,b=(subprocess.check_output([str(exe),str(elf),str(scenario)],timeout=45)for _ in range(2))
            if a!=b:raise ValueError("Repeated original emulator trace differs")
            traces.append(a)
    return traces

def measure(elf,simavr):
    traces=run(elf,simavr);observed=[summary(x)for x in traces]
    lines=traces[0].splitlines(keepends=True)
    i=next(i for i,x in enumerate(lines)if x.startswith(b"cs1,")and x.split(b",")[2]==b"0")
    lines[i]=lines[i].replace(b"cs1,",b"cs2,",1)
    for mutant in (b"".join(lines),traces[0].replace(b",80,1,0,9,799\n",b",80,1,0,9,399\n")):
        try:summary(mutant)
        except ValueError:pass
        else:raise ValueError("Incorrect select/clock mutant escaped")
    return {"scope":"exact_reconstructed_AVR_simavr_three_word_DigiLFO_peripheral_event_capture",
            "exact_ELF_sha256":ELF_SHA,"simavr_revision":SIM_REV,"simavr_library_sha256":LIB_SHA,
            "harness_source_sha256":sha256((ROOT/"scripts/len_digilfo_avr_probe.c").read_bytes()).hexdigest(),
            "repeated_traces_exact":True,"wrong_select_and_CTC_mutants_refused":True,
            "scenario_descriptions":["ADC0/1=0mV, low range, sine","ADC0/1=5000mV, high range, alternate waveform switch","ADC0/1=5000mV, high range, sine"],
            "observations":observed,"total_complete_frames":sum(x["frames"]for x in observed),
            "total_SPI_words":sum(x["SPI_words"]for x in observed),"nominal_timer_compare_cycles":800,
            "actual_physical_SCK_edges_measured":False,"actual_analog_DAC_voltage_qualified":False,
            "independent_waveform_word_oracle_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--elf",type=Path,required=True);p.add_argument("--simavr",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.elf,a.simavr),sort_keys=True,separators=(",",":"),allow_nan=False))
