"""Run exact original Envelope2 DAC send and interrupt source on host stubs.

The port/SPI observations are logical host instrumentation, not AVR register,
bus timing, DAC hardware, or physical equivalence evidence.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_envelope2_host_core import PREAMBLE, HARNESS, SKETCH, TABLES, extract, pinned
from scripts.check_len_envelope2_core_reference import SCENARIOS,FRESH,reference,inventory

def seam(s,start,end):
    if s.count(start)!=1:raise ValueError("Original SPI seam differs.")
    a=s.index(start)
    b=s.index(end,a+len(start))
    return s[a:b]

def spi_slices(s):
    return (
        seam(s,b"#define setBit(xPORT",b"#define clrBit(xPORT")+seam(s,b"#define clrBit(xPORT",b"\r\n"),
        seam(s,b"const byte pinSwLogLin1",b"\r\n\r\n"),
        seam(s,b"const byte pinGate1",b"\r\n\r\n"),
        seam(s,b"ADSREnvelope envelope1(",b"const SPISettings settings("),
        seam(s,b"const byte pinCS1",b"void initSPI()"),
        seam(s,b"void SPISendToDAC(",b"//\r\n// Timer Interrupt Handler"),
        seam(s,b"ISR(TIMER1_COMPA_vect)",b"//\r\n// Gate Interrupt Handlers"),
        seam(s,b"ISR(INT0_vect)",b"//\r\n// TaskBlinkLeds"),
    )

STUB=b"""
static byte PORTB=4;
struct SPIStub {
 unsigned count=0;
 word transfer16(word w){
  ++count;
  std::cout<<unsigned(PORTB)<<","<<w<<",";
  return 0;
 }
} SPI;
#define ISR(name) void name()
"""
def run(files,events):
    slices=spi_slices(files[SKETCH])
    joined=b"\n".join(slices)
    harness=HARNESS.replace(b"ADSREnvelope e1(0,1,4,5,4,2),e2(2,3,4,5,7,3);",b"").replace(
      b"ADSREnvelope* e[2]={&e1,&e2};",b"ADSREnvelope* e[2]={&envelope1,&envelope2};").replace(
      b"e[ch]->HandleGateInterrupt();",b"if(ch) INT1_vect(); else INT0_vect();").replace(
      b'std::cout<<e1.CurrentOutput()<<","<<e2.CurrentOutput()<<"\\n";\n    e1.Increment();e2.Increment();',
      b'unsigned before=SPI.count; TIMER1_COMPA_vect(); std::cout<<unsigned(PORTB)<<","<<SPI.count-before<<"\\n";')
    if b"e1.CurrentOutput" in harness or b"TIMER1_COMPA_vect();" not in harness:raise ValueError("Host harness seam differs.")
    src=PREAMBLE+b"\n".join(extract(files[SKETCH]))+STUB+joined+harness
    compiler=shutil.which("c++")
    if not compiler:raise ValueError("Host compiler unavailable.")
    with TemporaryDirectory() as tmp:
        p=Path(tmp);(p/"spi.cpp").write_bytes(src);(p/"numtables.h").write_bytes(files[TABLES])
        exe=p/"spi"
        subprocess.run([compiler,"-std=c++17","-O2",str(p/"spi.cpp"),"-o",str(exe)],check=True,capture_output=True,timeout=45)
        raw=subprocess.check_output([str(exe)],input=events.encode(),timeout=45)
        repeat=subprocess.check_output([str(exe)],input=events.encode(),timeout=45)
        if raw!=repeat:raise ValueError("SPI repeat differs.")
    data=[tuple(map(int,row.split(","))) for row in raw.decode().splitlines()]
    return data,{"original_SPI_slices_sha256":[sha256(s).hexdigest() for s in slices],"compiled_source_sha256":sha256(src).hexdigest(),"actual_trace_sha256":sha256(raw).hexdigest(),"repeat_exact":True}

def expected_trace(values):
    if any(not 0<=v<=4095 for pair in values for v in pair):raise ValueError("Outside nominal DAC input range.")
    return [(1,0x9000|a,1,0x1000|b,4,2) for a,b in values]

def measure(directory):
    files=pinned(directory);tables=inventory(files[TABLES]);rows=[]
    for name,events in {**SCENARIOS,**FRESH}.items():
        data,bound=run(files,events);values=reference(events,tables);want=expected_trace(values)
        mismatch=sum(a!=b for a,b in zip(data,want))+abs(len(data)-len(want))
        if mismatch:raise ValueError("Original SPI interrupt trace differs.")
        swapped=sum(a!=b for a,b in zip(data,expected_trace([(b,a) for a,b in values])))
        rows.append({"scenario":name,"frames":len(data),"transfer_words":2*len(data),"mismatches":mismatch,"swapped_channel_negative_control_different_frames":swapped,"bound_execution":bound})
    return {"scope":"actual_original_host_SPI_command_and_interrupt_logic","rows":rows,"both_transfers_cs_low_ldac_high":True,"ldac_low_cs_high_after_interrupt":True,"channel_order_B_then_A":True,"output_before_increment":True,"AVR_SPI_clock_verified":False,"AVR_interrupt_timing_verified":False,"physical_fidelity":"not_run","whole_circuit_DSP_qualified":False}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory),sort_keys=True,separators=(",",":"),allow_nan=False))
