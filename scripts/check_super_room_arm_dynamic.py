"""Original archived ROOM sandbox and control function with scheduled raw probes."""
import argparse
import json
import struct
import sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_super_room_intake import pinned
from scripts.check_super_room_elf_tables import initializer
from scripts.check_super_room_arm_signal import evaluate

PROFILES=(("pulse",0.,0.,0.,0.,18000),("zero_size",0.,0.,0.,0.,8192))
RAW_PROFILES=((512,768,540,800),(128,512,250,400),(900,1015,750,1023),(1023,1023,0,1022),(250,700,350,900))
INTERVAL=5
def events(frames,offset):
    return {i:RAW_PROFILES[(i//3000+offset)%len(RAW_PROFILES)]for i in range(0,frames,INTERVAL)}

def measure(directory):
    d=pinned(directory);elf=d["ROOM_2024.elf"]
    if elf!=d["Debug-ROOM_2024.elf"]:raise ValueError("Duplicate archive differs")
    sine=struct.unpack("<1024H",initializer(d["big_sine_wave.h"].decode(),"sine_10b","H")[0])
    expo=struct.unpack("<1024f",initializer(d["float_expo_table.c"].decode(),"float_expo_table","f")[0])
    rows=[evaluate(elf,sine,p,events(p[-1],i),expo)for i,p in enumerate(PROFILES)]
    return {"scope":"ROOM_archived_Cortex_M4_sandbox_signal_and_control_function_synthetic_schedule",
            "ELF_sha256":sha256(elf).hexdigest(),"raw_profiles":RAW_PROFILES,"synthetic_update_interval_samples":INTERVAL,
            "rows":rows,"frames":sum(r["frames"]for r in rows),"exact_frames":sum(r["exact_frames"]for r in rows),
            "control_updates":sum(r["control_updates"]for r in rows),"exact_control_updates":sum(r["exact_control_updates"]for r in rows),
            "all_final_rings_exact":all(r["ring_exact"]for r in rows),"actual_timer_phase_or_interrupts_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
