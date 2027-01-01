"""Exact author TIM3 source clock events in mock-driver host fixture, no real timing/MMIO."""
import argparse,ctypes,itertools,json,math,re,subprocess,sys,tempfile
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_super_phrsr_intake import pinned
from scripts.check_super_phrsr_visual_firmware import MAIN,uncomment

SEED_PHASES=(0,1<<27,(1<<27)-1,0xffffffff)
RATES=(0,100,4095)
FIELDS32=("seq_phase_accumulator","seq_phase_increment")
FIELDS16=("rate_pot_val","DC_pot_val","seq_a_length","seq_a_start","seq_a_count","seq_a_index",
          "seq_b_length","seq_b_start","seq_b_count","seq_b_index","mock_steps","mock_dac_value","mock_dac_writes")
FIELDS8=("left_button_state","right_button_state","steps_button_state","clk_in_state","last_clk_in_state",
         "last_steps_button_state","last_left_button_state","last_right_button_state","steps_a_flag","steps_b_flag",
         "clk_out","last_clk_out","mock_clock","mock_interrupt")
FIELDS=FIELDS32+FIELDS16+FIELDS8+("delayed_clk",)
OBS=("seq_phase_accumulator","seq_phase_increment","last_clk_in_state","last_clk_out","delayed_clk","mock_steps","mock_dac_value","mock_dac_writes")

def extract(source):
    text=source.decode("utf-8")
    m=re.search(r"^void TIM3_IRQHandler\(void\)\s*\{.*?\n\}\s*(?=void DMA1_Channel1_IRQHandler)",text,re.M|re.S)
    if not m:raise ValueError("Original ISR boundary changed")
    for key,val in (("RATE_MULTIPLIER","1"),("RATE_OFFSET","16000"),("CLOCK_SHIFT","5"),("EXPONENT","1.9")):
        if not re.search(r"^#define "+key+r"\s+"+re.escape(val)+r"\s*$",text,re.M):raise ValueError("Original clock constant changed")
    code=uncomment(m[0])
    calls=set(re.findall(r"\b([A-Za-z_]\w*)\s*\(",code))-{"if","TIM3_IRQHandler"}
    if calls!={"TIM_GetITStatus","TIM_ClearITPendingBit","GPIO_ReadInputDataBit","step_increment","pow","DAC_SetChannel1Data"}:
        raise ValueError("Unexpected call in selected routine")
    return m[0]

def build(directory,code,name):
    harness="""#include <stdint.h>
#include <math.h>
#define RATE_MULTIPLIER 1
#define RATE_OFFSET 16000
#define CLOCK_SHIFT 5
#define EXPONENT 1.9
#define TIM3 3
#define TIM_IT_Update 1
#define RESET 0
#define GPIOA 1
#define GPIOB 2
#define LEFT_BUTTON 4
#define RIGHT_BUTTON 1
#define STEPS_BUTTON 2
#define CLOCK_IN 7
#define DAC2 2
#define DAC_Align_12b_R 0
"""
    for typ,fields in (("uint32_t",FIELDS32),("uint16_t",FIELDS16),("uint8_t",FIELDS8),("int8_t",("delayed_clk",))):
        harness+="volatile "+typ+" "+",".join(fields)+";\n"
    harness+="""
volatile uint16_t ADC[2];
int TIM_GetITStatus(int a,int b){(void)a;(void)b;return mock_interrupt;}
void TIM_ClearITPendingBit(int a,int b){(void)a;(void)b;}
int GPIO_ReadInputDataBit(int port,int pin){return (port==GPIOB && pin==CLOCK_IN)?mock_clock:1;}
void step_increment(void){mock_steps++;}
void DAC_SetChannel1Data(int a,int b,uint16_t value){(void)a;(void)b;mock_dac_value=value;mock_dac_writes++;}
"""
    c=Path(directory)/(name+".c");so=Path(directory)/(name+".so");c.write_text(harness+code+"\n")
    subprocess.run(["cc","-std=c11","-O2","-Wall","-Wextra","-Werror","-shared","-fPIC",str(c),"-lm","-o",str(so)],capture_output=True,check=True,timeout=30)
    lib=ctypes.CDLL(str(so));lib.TIM3_IRQHandler.argtypes=[];lib.TIM3_IRQHandler.restype=None
    return lib

def var(lib,k):
    typ=ctypes.c_uint32 if k in FIELDS32 else ctypes.c_uint16 if k in FIELDS16 else ctypes.c_uint8 if k in FIELDS8 else ctypes.c_int8
    return typ.in_dll(lib,k)

def observed(lib,state):
    for k in FIELDS:var(lib,k).value=state.get(k,0)
    (ctypes.c_uint16*2).in_dll(lib,"ADC")[:]=[state["DC_pot_val"],state["rate_pot_val"]]
    lib.TIM3_IRQHandler()
    return {k:var(lib,k).value for k in OBS}

def reference(state):
    s={k:v for k,v in state.items()}
    if not s["mock_interrupt"]:return {k:s.get(k,0)for k in OBS}
    externally_falling=s["last_clk_in_state"]==1 and s["mock_clock"]==0
    externally_rising=s["last_clk_in_state"]==0 and s["mock_clock"]==1
    if externally_falling:
        s["seq_phase_accumulator"]=0;s["mock_steps"]+=1;s["delayed_clk"]=2
    elif externally_rising:s["delayed_clk"]=-2
    internal=(s["seq_phase_accumulator"]>>27)&1
    s["seq_phase_increment"]=int(math.pow(s["rate_pot_val"],1.9)+16000)
    s["seq_phase_accumulator"]=(s["seq_phase_accumulator"]+s["seq_phase_increment"])%(1<<32)
    if internal==0 and s["last_clk_out"]==1:
        s["mock_steps"]+=1;s["delayed_clk"]=2
    elif internal==1 and s["last_clk_out"]==0:s["delayed_clk"]=-2
    s["last_clk_out"]=internal;s["last_clk_in_state"]=s["mock_clock"]
    if abs(s["delayed_clk"])==1:
        s["mock_dac_value"]=4095 if s["delayed_clk"]>0 else 0
        s["mock_dac_writes"]+=1
    s["delayed_clk"]-=int(s["delayed_clk"]>0)-int(s["delayed_clk"]<0)
    return {k:s.get(k,0)for k in OBS}

def measure(directory):
    code=extract(pinned(directory)[MAIN]);digest=sha256();mismatches=[];double_count=0;writes=0;mutation=0;cases=0
    with tempfile.TemporaryDirectory()as temp:
        lib=build(temp,code,"orig")
        altered=build(temp,code.replace("delayed_clk = 2;","delayed_clk = 1;"),"early")
        for phase,rate,previous,external,last_internal,delay,enabled in itertools.product(SEED_PHASES,RATES,(0,1),(0,1),(0,1),(-2,-1,0,1,2),(0,1)):
            s={"seq_phase_accumulator":phase,"rate_pot_val":rate,"DC_pot_val":1234,
               "last_clk_in_state":previous,"mock_clock":external,"last_clk_out":last_internal,
               "delayed_clk":delay,"mock_interrupt":enabled,"mock_steps":0,"mock_dac_value":2048,"mock_dac_writes":0,
               "last_steps_button_state":1,"last_left_button_state":1,"last_right_button_state":1}
            want=reference(s);actual=observed(lib,s)
            if actual!=want:mismatches.append({"case":cases,"observed":actual,"reference":want})
            double_count+=actual["mock_steps"]==2;writes+=actual["mock_dac_writes"]
            mutation+=observed(altered,s)!=want
            digest.update(json.dumps(actual,sort_keys=True,separators=(",",":")).encode()+b"\n")
            cases+=1
    if not mutation:raise ValueError("Early clock mutation escaped")
    return {"scope":"exact_author_TIM3_clock_events_with_mock_GPIO_ADC_and_DAC_only",
            "source_function_sha256":sha256(code.encode()).hexdigest(),"cases":cases,"mismatches":mismatches,
            "observations_sha256":digest.hexdigest(),"simultaneous_two_step_callback_cases":double_count,
            "mock_clock_DAC_writes":writes,"early_clock_mutation_detected_cases":mutation,
            "button_conditions":"all buttons released; no sequence routine executed in this fixture",
            "actual_interrupt_and_ADC_timing_qualified":False,"firmware_ELF_executed_or_flashed":False,
            "hardware_state_reachability_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
