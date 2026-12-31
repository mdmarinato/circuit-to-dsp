"""Actual full-width phase rollover and sustained timing for both original modes."""
import argparse,json,subprocess,sys
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_digilfo_intake import pinned
from scripts.check_len_digilfo_table_generator import parse as tables
from scripts.check_len_digilfo_avr_frames import run,parse,summary,ELF_SHA,LIB_SHA,SIM_REV
from scripts.check_len_digilfo_avr_words import compare,FRAME_SHA
END=21000000

def measure(directory,elf,simavr):
    files=pinned(directory);a=tables(files["firmware/DigiLFO/numtables.h"].decode())
    prior=(ROOT/"database/source-revision-audits/len-digilfo-avr-frames-569.json").read_bytes()
    if sha256(prior).hexdigest()!=FRAME_SHA:raise ValueError("Prior exact frame identity differs")
    prior=json.loads(prior)
    # Changed harness accepts a bounded run length; default captures still match exact old hashes.
    if any(sha256(x).hexdigest()!=prior["observations"][i]["raw_trace_sha256"]for i,x in enumerate(run(elf,simavr))):
        raise ValueError("Default harness observations changed after extended runtime support")
    lib=simavr/"simavr/obj-x86_64-linux-gnu";results=[]
    with TemporaryDirectory()as tmp:
        probe=Path(tmp)/"probe"
        subprocess.run(["gcc","-O2","-I"+str(simavr/"simavr/sim"),str(ROOT/"scripts/len_digilfo_avr_probe.c"),
                        "-L"+str(lib),"-Wl,-rpath,"+str(lib),"-lsimavr","-o",str(probe)],check=True,timeout=30)
        for scenario in (1,2):
            r1,r2=(subprocess.check_output([str(probe),str(elf),str(scenario),str(END)],timeout=90)for _ in range(2))
            if r1!=r2:raise ValueError("Extended original emulator repeat differs")
            records,_,_=parse(r1);stats=compare(records,a["SineTable"],a["FreqMapTable"]);timing=summary(r1)
            wraps=[{"entry_cycle":r["entry_cycle"],"post_latch_cycle":r["latch_cycle"],"before":r["entry"]["phase"],
                    "increment":r["entry"]["increment"],"after":r["exit"]["phase"],"sine":r["entry"]["sine"],"words":r["words"]}
                    for r in records if r["exit"]["phase"]<r["entry"]["phase"]]
            if len(wraps)!=1 or wraps[0]["sine"]!=(1 if scenario==2 else 0)or not timing["nominal_800_cycle_deadline_met_for_all_ISR_durations"]:
                raise ValueError("Actual full-width rollover/mode or duration differs")
            results.append({"scenario":scenario,"integer_oracle":stats,"actual_full_width_rollover_events":wraps,
                            "pending_latency_cycles_min_max":timing["pending_latency_cycles_min_max"],
                            "ISR_duration_cycles_min_max":timing["ISR_duration_cycles_min_max"],
                            "latch_interval_cycles_min_max":timing["latch_interval_cycles_min_max"],
                            "pending_interval_counts":timing["actual_pending_interval_counts"],"raw_trace_sha256":sha256(r1).hexdigest()})
    return {"scope":"actual_extended_DigiLFO_AVR_full_32bit_phase_rollover_both_modes","exact_ELF_sha256":ELF_SHA,
            "simavr_revision":SIM_REV,"simavr_library_sha256":LIB_SHA,"run_length_cycles":END,
            "default_CP569_trace_hashes_unchanged":True,"repeated_extended_raw_traces_equal":True,"observations":results,
            "total_exact_SPI_words":sum(x["integer_oracle"]["exact_SPI_word_comparisons"]for x in results),
            "total_exact_LED_values":sum(x["integer_oracle"]["exact_LED_value_comparisons"]for x in results),
            "physical_DAC_output_verified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);p.add_argument("--elf",type=Path,required=True);p.add_argument("--simavr",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.elf,a.simavr),sort_keys=True,separators=(",",":"),allow_nan=False))
