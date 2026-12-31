"""Execute only original CC0 step_increment in host fixture; no firmware image/MMIO."""
import argparse,ctypes,json,random,re,subprocess,sys,tempfile
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_super_phrsr_intake import pinned
from scripts.check_super_phrsr_visual_firmware import MAIN,uncomment

FIELDS16=("seq_index","seq_a_index","seq_b_index","seq_a_count","seq_b_count","seq_a_start","seq_b_start",
          "seq_a_length","seq_b_length","DC_pot_val")
FIELDS8=("steps_a_flag","steps_b_flag","left_button_state","right_button_state")
FIELDS=FIELDS16+FIELDS8
ARRAYS=("seq_a","seq_b")
OUT=("dac_ch1","dac_ch2")
SEED=645
TRACES=128
STEPS=16

def extract(source):
    t=source.decode("utf-8")
    m=re.search(r"^void step_increment\(\)\s*\{.*\}\s*\Z",t,re.M|re.S)
    if not m or not re.search(r"^#define NUM_STEPS\s+16\s*$",t,re.M):
        raise ValueError("Original function or sequence constant changed")
    code=uncomment(m[0])
    calls=set(re.findall(r"\b([A-Za-z_]\w*)\s*\(",code))-{"if","step_increment"}
    if calls!={"DAC_SetChannel1Data","DAC_SetChannel2Data"}:
        raise ValueError("Unexpected function call in selected routine")
    return m[0]

def build(directory,code,name):
    harness="#include <stdint.h>\n#define NUM_STEPS 16\n#define DAC1 1\n#define DAC_Align_12b_R 0\n"
    harness+="volatile uint16_t "+",".join(FIELDS16)+";\nvolatile uint8_t "+",".join(FIELDS8)+";\n"
    harness+="volatile uint16_t seq_a[16],seq_b[16],dac_ch1,dac_ch2;\n"
    harness+="void DAC_SetChannel1Data(int a,int b,uint16_t x){(void)a;(void)b;dac_ch1=x;}\n"
    harness+="void DAC_SetChannel2Data(int a,int b,uint16_t x){(void)a;(void)b;dac_ch2=x;}\n"
    c=Path(directory)/(name+".c");so=Path(directory)/(name+".so");c.write_text(harness+code+"\n")
    subprocess.run(["cc","-std=c11","-O2","-Wall","-Wextra","-Werror","-shared","-fPIC",str(c),"-o",str(so)],check=True,capture_output=True,timeout=30)
    lib=ctypes.CDLL(str(so));lib.step_increment.argtypes=[];lib.step_increment.restype=None
    return lib

def get(lib,k):
    if k in ARRAYS:return (ctypes.c_uint16*16).in_dll(lib,k)
    return (ctypes.c_uint8 if k in FIELDS8 else ctypes.c_uint16).in_dll(lib,k)

def write(lib,state):
    for k,x in state.items():
        v=get(lib,k)
        if k in ARRAYS:v[:]=x
        else:v.value=x

def read(lib):
    return {k:list(get(lib,k))if k in ARRAYS else get(lib,k).value for k in (*FIELDS,*ARRAYS,*OUT)}

def reference(before):
    s={k:list(v)if isinstance(v,list)else v for k,v in before.items()}
    s["seq_index"]=(s["seq_index"]+1)%65536
    for lane,button in (("a","left_button_state"),("b","right_button_state")):
        pre="seq_"+lane+"_";flag=s["steps_"+lane+"_flag"]
        index=(s[pre+"index"]+1)%16
        count=(s[pre+"count"]+1)%65536
        length=min(16,s[pre+"length"]+int(flag==1))
        if flag!=1 and count>=length and length!=16:
            index,count=s[pre+"start"],0
        s[pre+"index"],s[pre+"count"],s[pre+"length"]=index,count,length
        if flag==0 and s[button]==0:s["seq_"+lane][index]=s["DC_pot_val"]
    s["dac_ch1"]=s["seq_b"][s["seq_b_index"]]
    s["dac_ch2"]=s["seq_a"][s["seq_a_index"]]
    return s

def initial(rng,i):
    s={"seq_index":rng.choice((0,65535,rng.randrange(65536))),"DC_pot_val":rng.randrange(4096)}
    for lane,button in (("a","left_button_state"),("b","right_button_state")):
        pre="seq_"+lane+"_"
        s.update({pre+"index":rng.randrange(16),pre+"start":rng.randrange(16),
                  pre+"count":rng.choice((0,15,65535,rng.randrange(65536))),
                  pre+"length":rng.choice((0,1,15,16,17,rng.randrange(16))),
                  "steps_"+lane+"_flag":rng.randrange(2),button:rng.randrange(2),
                  "seq_"+lane:[rng.randrange(4096)for _ in range(16)]})
    return s

def measure(directory):
    files=pinned(directory);source=files[MAIN];code=extract(source)
    rng=random.Random(SEED);digest=sha256();mismatches=[]
    with tempfile.TemporaryDirectory()as tmp:
        original=build(tmp,code,"orig")
        mutants={"wrong_ring_mask":build(tmp,code.replace("NUM_STEPS - 1","NUM_STEPS - 2"),"mask"),
                 "wrong_DAC_sequence":build(tmp,code.replace("seq_b[seq_b_index]);","seq_a[seq_a_index]);"),"dac")}
        mutant_detected={k:0 for k in mutants}
        for trace in range(TRACES):
            state=initial(rng,trace)
            for step in range(STEPS):
                state.update({"DC_pot_val":rng.randrange(4096),**{k:rng.randrange(2)for k in FIELDS8}})
                before={k:list(v)if isinstance(v,list)else v for k,v in state.items()if k not in OUT}
                expected=reference(before)
                write(original,before);original.step_increment();actual=read(original)
                if actual!=expected:mismatches.append([trace,step])
                digest.update(json.dumps(actual,sort_keys=True,separators=(",",":")).encode()+b"\n")
                for name,lib in mutants.items():
                    write(lib,before);lib.step_increment()
                    mutant_detected[name]+=read(lib)!=expected
                state=expected
    if not all(mutant_detected.values()):raise ValueError("Mutation escaped")
    return {"scope":"exact_author_step_increment_host_extraction_with_mock_DAC_not_firmware_execution",
            "source_main_sha256":sha256(source).hexdigest(),"extracted_function_sha256":sha256(code.encode()).hexdigest(),
            "seed":SEED,"traces":TRACES,"steps_per_trace":STEPS,"state_comparisons":TRACES*STEPS,
            "comparison_digest_sha256":digest.hexdigest(),"mismatches":mismatches,
            "mutant_detected_observations":mutant_detected,
            "includes_synthetic_uint16_wrap_and_length_boundaries":True,
            "actual_hardware_reachability_qualified":False,"actual_TIM3_ISR_and_ADC_timing_qualified":False,
            "firmware_ELF_executed_or_flashed":False,"source_to_binary_reproducibility_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
