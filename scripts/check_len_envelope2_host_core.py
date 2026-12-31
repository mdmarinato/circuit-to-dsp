"""Compile exact extracted Envelope2 ADSR algorithm with host I/O stubs.

No AVR binary, timer, interrupt scheduling, ADC multiplexer, SPI or physical
DAC emulation. Original source remains external and unchanged. Only exact
Word32 definition, control helper functions, and ADSREnvelope core are
included; fixed-width aliases and little-endian host check are explicit.
This diagnostic is not an AVR ABI equivalence or hardware claim.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_envelope2_intake import pinned,HASHES

SKETCH="firmware/Envelope2/Envelope2.ino"
TABLES="firmware/Envelope2/numtables.h"
MAX_TICKS=2000000


def extract(sketch):
    def segment(start,stop):
        a=sketch.find(start)
        if a<0 or sketch.count(start)!=1:raise ValueError("Exact original firmware seam differs.")
        b=sketch.find(stop,a+len(start))
        if b<0:raise ValueError("Exact original firmware end seam differs.")
        return sketch[a:b]
    # The selected slices are byte-for-byte original, including CRLF.
    word=segment(b"struct Word32\r\n",b"//\r\n// Data tables")
    controls=segment(b"int readDigitalPin(byte pin)\r\n",b"//\r\n// Envelope Implementation")
    envelope=segment(b"class ADSREnvelope\r\n",b"#ifdef DEBUG_ENV_DUMP\r\nvoid ADSREnvelope::Dump()")
    return word,controls,envelope


PREAMBLE=b"""#include <cstdint>
#include <iostream>
#include <limits>
using byte=uint8_t;
using word=uint16_t;
static_assert(sizeof(uint32_t)==4 && sizeof(word)==2 && sizeof(byte)==1);
#define HIGH 1
#define LOW 0
#define PMEMB(addr) (*(addr))
#define PMEMW(addr) (*(addr))
#define PMEMD(addr) (*(addr))
static unsigned adc[6]={};
static int digital[8]={};
static unsigned analogRead(byte p){return adc[p];}
static int digitalRead(byte p){return digital[p];}
#include "numtables.h"
"""
HARNESS=br"""
int main(){
 Word32 check(0x01020304u);
 if(check.b0!=4 || check.b1!=3 || check.b2!=2 || check.b3!=1)return 2;
 ADSREnvelope e1(0,1,4,5,4,2),e2(2,3,4,5,7,3);
 ADSREnvelope* e[2]={&e1,&e2};char op;long total=0;
 while(std::cin>>op){
  if(op=='C'){
   unsigned ch,a,d,s,r,log;
   if(!(std::cin>>ch>>a>>d>>s>>r>>log)||ch>1||a>1023||d>1023||s>1023||r>1023||log>1)return 3;
   adc[2*ch]=a;adc[2*ch+1]=d;adc[4]=s;adc[5]=r;
   digital[ch?7:4]=log?LOW:HIGH;
   e[ch]->ReadControls();
  }else if(op=='G'){
   unsigned ch,g;
   if(!(std::cin>>ch>>g)||ch>1||g>1)return 3;
   digital[ch?3:2]=g?HIGH:LOW;
   e[ch]->HandleGateInterrupt();
  }else if(op=='T'){
   long n;if(!(std::cin>>n)||n<1||n>2000000-total)return 3;
   total+=n;
   for(long i=0;i<n;++i){
    std::cout<<e1.CurrentOutput()<<","<<e2.CurrentOutput()<<"\n";
    e1.Increment();e2.Increment();
   }
  }else return 3;
 }
}
"""


def compile_run(files,events):
    if not isinstance(events,str) or len(events)>262144:raise ValueError("Bounded authored host events required.")
    slices=extract(files[SKETCH]);cxx=shutil.which("c++")
    if not cxx:raise ValueError("Host compiler unavailable.")
    with TemporaryDirectory(prefix="c2d-envelope2-host-core-") as tmp:
        root=Path(tmp)
        original=b"".join(slices)
        source=PREAMBLE+original+HARNESS
        (root/"core.cpp").write_bytes(source);(root/"numtables.h").write_bytes(files[TABLES])
        exe=root/"core"
        subprocess.run([cxx,"-std=c++17","-O2","-Wall","-Wextra",str(root/"core.cpp"),"-o",str(exe)],
                       capture_output=True,check=True,timeout=45)
        encoded=events.encode("ascii")
        raw=subprocess.check_output([str(exe)],input=encoded,timeout=45)
        second=subprocess.check_output([str(exe)],input=encoded,timeout=45)
        if raw!=second:raise ValueError("Exact host repeat differs.")
    output=[]
    for line in raw.decode("ascii").splitlines():
        p=line.split(",")
        if len(p)!=2 or any(not x.isdecimal() for x in p):raise ValueError("Actual core output malformed.")
        output.append(tuple(map(int,p)))
    return output,{"compiler":subprocess.check_output([cxx,"--version"],text=True).splitlines()[0],
            "sketch_sha256":HASHES[SKETCH],"table_header_sha256":HASHES[TABLES],
            "original_extracted_sha256":sha256(original).hexdigest(),
            "original_slice_sha256":[sha256(x).hexdigest() for x in slices],
            "compiled_source_sha256":sha256(source).hexdigest(),"events_sha256":sha256(encoded).hexdigest(),
            "actual_output_sha256":sha256(raw).hexdigest(),"repeat_exact":True}


SCENARIOS={
    "linear_full":"C 0 90 80 512 80 0\nG 0 1\nT 6000\nG 0 0\nT 6000\n",
    "log_full":"C 1 90 80 512 80 1\nG 1 1\nT 12000\nG 1 0\nT 12000\n",
    "retrigger":"C 0 200 80 333 100 1\nG 0 1\nT 200\nG 0 0\nT 100\nG 0 1\nT 3000\nG 0 0\nT 5000\n",
    "independent":"C 0 25 90 256 80 0\nC 1 120 70 777 100 1\nG 0 1\nT 700\nG 1 1\nT 900\nG 0 0\nT 1000\nC 1 120 70 200 100 1\nT 1000\nG 1 0\nT 5000\n",
}


def measure(directory):
    files=pinned(directory);rows=[]
    for name,events in SCENARIOS.items():
        data,bound=compile_run(files,events)
        rows.append({"scenario":name,"frames":len(data),"headerless_csv_sha256":bound["actual_output_sha256"],
                     "minimum":[min(v[c] for v in data) for c in (0,1)],
                     "maximum":[max(v[c] for v in data) for c in (0,1)],
                     "first":list(data[0]),"last":list(data[-1]),
                     "out_of_nominal_12bit_samples":sum(x>4095 for v in data for x in v),
                     "bound_execution":bound})
    return {"scope":"actual_original_extracted_host_ADSR_core_only","rows":rows,
            "host_width_aliases_explicit":True,"little_endian_verified":True,
            "AVR_integer_promotion_equivalence_verified":False,"AVR_firmware_compiled":False,
            "hardware_timing_qualified":False,"physical_fidelity":"not_run","whole_circuit_DSP_qualified":False}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory),sort_keys=True,separators=(",",":"),allow_nan=False))
