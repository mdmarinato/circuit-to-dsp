"""Isolated author clock source steady ticks vs integer phase oracle; no actual hardware timing."""
import argparse,json,math,sys,tempfile
from fractions import Fraction
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_super_phrsr_intake import pinned
from scripts.check_super_phrsr_visual_firmware import MAIN
from scripts.check_super_phrsr_clock_events import extract,build,observed,OBS
PRIOR_SHA="24959a1cc6844e7c9864f4a18b19d67698361fb273c7740ececdcb3650cb41cc"
CONDITIONS=((0,65536),(1024,16384),(2048,16384),(4095,16384))
CYCLE=1<<28

def oracle(rate,ticks):
    increment=int(math.pow(rate,1.9)+16000)
    previous=0;last_dac=0;writes=steps=0;pending=0;falls=[];rows=[]
    for tick in range(ticks):
        bit=((tick*increment)//(1<<27))%2
        delay=0
        if bit!=previous:
            if bit==0:steps+=1;falls.append(tick);delay=1
            else:delay=-1
        elif pending:
            last_dac=4095 if pending>0 else 0;writes+=1
        rows.append({"seq_phase_accumulator":((tick+1)*increment)%(1<<32),"seq_phase_increment":increment,
                     "last_clk_in_state":1,"last_clk_out":bit,"delayed_clk":delay,
                     "mock_steps":steps,"mock_dac_value":last_dac,"mock_dac_writes":writes})
        pending=delay;previous=bit
    return increment,falls,rows

def measure(directory):
    source=pinned(directory)[MAIN]
    prior=(ROOT/"database/source-revision-audits/super-phrsr-static-timer-669.json").read_bytes()
    if sha256(prior).hexdigest()!=PRIOR_SHA:raise ValueError("Pinned static timer witness differs")
    timer=json.loads(prior)["nominal_clock"]["nominal_update_rate_fraction_Hz"]
    timer_rate=Fraction(*timer)
    code=extract(source);summaries=[]
    with tempfile.TemporaryDirectory()as tmp:
        lib=build(tmp,code,"orig")
        for rate,ticks in CONDITIONS:
            inc,falls,expected=oracle(rate,ticks)
            state={"seq_phase_accumulator":0,"seq_phase_increment":0,"rate_pot_val":rate,"DC_pot_val":1234,
                   "mock_clock":1,"last_clk_in_state":1,"last_clk_out":0,"delayed_clk":0,"mock_interrupt":1,
                   "mock_steps":0,"mock_dac_value":0,"mock_dac_writes":0,
                   "last_steps_button_state":1,"last_left_button_state":1,"last_right_button_state":1}
            digest=sha256();bad=0;actual_falls=[]
            for n,want in enumerate(expected):
                old=state["mock_steps"];got=observed(lib,state)
                if got!=want:bad+=1
                if got["mock_steps"]!=old:actual_falls.append(n)
                digest.update(json.dumps(got,sort_keys=True,separators=(",",":")).encode()+b"\n")
                state.update(got)
            if actual_falls!=falls:raise ValueError("Source edge sequence differs")
            theoretical=timer_rate*inc/CYCLE
            summaries.append({"fixed_rate_pot_ADC_code":rate,"synthetic_ticks":ticks,"phase_increment":inc,
                              "observations_sha256":digest.hexdigest(),"mismatching_ticks":bad,
                              "step_callbacks":len(actual_falls),"first_fall_tick":actual_falls[0]if actual_falls else None,
                              "fall_interval_ticks":sorted(set(b-a for a,b in zip(actual_falls,actual_falls[1:]))),
                              "mock_DAC_writes":state["mock_dac_writes"],
                              "nominal_steady_step_rate_fraction_Hz":[theoretical.numerator,theoretical.denominator],
                              "nominal_steady_step_rate_Hz":float(theoretical)})
    return {"scope":"original_isolated_TIM3_steady_internal_clock_against_integer_phase_oracle",
            "nominal_timer_receipt_sha256":PRIOR_SHA,"synthetic_ticks":sum(v["synthetic_ticks"]for v in summaries),
            "mismatching_ticks":sum(v["mismatching_ticks"]for v in summaries),"rows":summaries,
            "all_buttons_released_external_GPIO_held_high":True,
            "wrong_half_cycle_rate_multiplier":2,"hardware_ISR_frequency_and_jitter_qualified":False,
            "firmware_ELF_executed_or_flashed":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
