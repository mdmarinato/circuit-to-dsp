"""Actual original control-multiplex task and LED mapping on logical host stubs.

No AVR ADC, DG413 analog settling, PWM or scheduler timing measurement.
"""
import argparse,json
from hashlib import sha256
from pathlib import Path
import shutil,subprocess,sys
from tempfile import TemporaryDirectory
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_envelope2_host_core import SKETCH,TABLES,PREAMBLE,extract,pinned
from scripts.check_len_envelope2_spi import seam
from scripts.check_len_envelope2_core_reference import inventory

HEADER="firmware/Envelope2/TimedTask.h"
TIMES=(0,1,2,3,4,5,6,7,49,50,51,53,98,99,100,109,151,152,200,201,250,305)
STUB=br"""
#include "TimedTask.h"
static unsigned mux=0;
static void digitalWrite(byte pin,int state){
 std::cout<<"MUX,"<<unsigned(pin)<<","<<state<<"\n"; mux=state;
}
static void analogWrite(byte pin,byte val){
 std::cout<<"LED,"<<unsigned(pin)<<","<<unsigned(val)<<"\n";
}
"""
HARNESS=br"""
int main(){
 unsigned long t;
 while(std::cin>>t){
  std::cout<<"TIME,"<<t<<"\n";
  taskReadControls.Tick(t);
  taskBlinkLEDs.Tick(t);
 }
 for(unsigned i=0;i<4096;i++){
  std::cout<<"CODE,"<<i<<"\n";
  TaskBlinkLeds::blinkLED(5,word(i));
 }
}
"""
def measure(directory):
    files=pinned(directory);s=files[SKETCH];tables=inventory(files[TABLES])
    # Use the exact source task definitions, header and actual core. Replace
    # only the harness's ADC/digital stub bodies to report the logical call.
    pre=PREAMBLE.replace(b"return adc[p];",b'std::cout<<"ADC,"<<unsigned(p)<<"\\n";return adc[p];').replace(
      b"return digital[p];",b'std::cout<<"DIG,"<<unsigned(p)<<"\\n";return digital[p];')
    io=seam(s,b"const byte pinSwLogLin1",b"void initIOPins()")
    glob=seam(s,b"ADSREnvelope envelope1(",b"//\r\n// SPI Interface to DACs")
    tasks=seam(s,b"class TaskBlinkLeds",b"#ifdef DEBUG_WATCHDOG")
    src=pre+STUB+b"\n"+b"\n".join(extract(s))+io+glob+tasks+HARNESS
    cxx=shutil.which("c++")
    if not cxx:raise ValueError("Host compiler unavailable.")
    with TemporaryDirectory() as tmp:
        p=Path(tmp);(p/"tasks.cpp").write_bytes(src);(p/"TimedTask.h").write_bytes(files[HEADER]);(p/"numtables.h").write_bytes(files[TABLES])
        exe=p/"tasks";subprocess.run([cxx,"-std=c++17","-O2",str(p/"tasks.cpp"),"-o",str(exe)],check=True,capture_output=True,timeout=45)
        events=(" ".join(map(str,TIMES))+"\n").encode()
        raw=subprocess.check_output([str(exe)],input=events,timeout=45)
        if raw!=subprocess.check_output([str(exe)],input=events,timeout=45):raise ValueError("Original task host trace differs on repeat.")
    want=[];previous_control=previous_led=0;control_ticks=[];led_ticks=[]
    for t in TIMES:
        want.append(f"TIME,{t}")
        if t-previous_control>=50:
            control_ticks.append(t);previous_control=t
            want += ["MUX,9,1","DIG,4","ADC,0","ADC,1","ADC,4","ADC,5",
                     "MUX,9,0","DIG,7","ADC,2","ADC,3","ADC,4","ADC,5"]
        if t-previous_led>=3:
            led_ticks.append(t);previous_led=t
            want += [f"LED,5,{tables['LEDMap'][0]}",f"LED,6,{tables['LEDMap'][0]}"]
    for code in range(4096):
        want += [f"CODE,{code}",f"LED,5,{tables['LEDMap'][code>>4]}"]
    observed=raw.decode().splitlines()
    if observed!=want:
        mismatch=next(((i,x,y) for i,(x,y) in enumerate(zip(observed,want)) if x!=y),None)
        raise ValueError(f"Exact task trace differs: {mismatch}; lengths {len(observed)}, {len(want)}")
    return {"scope":"actual_original_host_mux_task_and_LED_mapping","source_header_sha256":sha256(files[HEADER]).hexdigest(),
            "source_task_slice_sha256":sha256(tasks).hexdigest(),"compiled_source_sha256":sha256(src).hexdigest(),
            "actual_trace_sha256":sha256(raw).hexdigest(),"caller_timestamps":TIMES,
            "observed_control_task_ticks":control_ticks,"observed_LED_task_ticks":led_ticks,"trace_rows":len(want),
            "control_ADC_reads":len(control_ticks)*8,"LED_code_mapping_comparisons":4096,
            "repeat_exact":True,"second_mux_pin_macro_disabled":True,
            "AVR_millis_wrap_equivalence_verified":False,"ADC_mux_settling_measured":False,"physical_PWM_measured":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory),sort_keys=True,separators=(",",":"),allow_nan=False))
