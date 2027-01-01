"""Bounded execution of archived ARM control function, separate original source host."""
import argparse
import json
import struct
import subprocess
import sys
import tempfile
from hashlib import sha256
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_super_chorus_intake import pinned
from scripts.check_super_chorus_archive import load_payload,exact
from scripts.check_super_chorus_elf_tables import initializer
from scripts.check_super_chorus_controls import FILES,STUB
from scripts.check_super_chorus_signal_host import f,bits

ENTRY=0x08001fc0
END=0x08002096
RETURN=0x0800fff0
PARAM=0x20009000
GLOBALS=(0x20007660,0x2000765c,0x200075f8,0x200075ec)
PROFILES=((0,1900,0,0,0),(1023,1900,1020,1020,1023),(1023,1900,1023,1023,1023),
          (500,1900,512,512,500),(250,0,1021,1022,100),(250,4095,1022,1021,900),
          (100,1800,1,17,512),(600,2048,1020,1023,0),(1023,4095,1023,0,1023))
STEPS=(1,2,16,64,256,1024)
HOST=r'''
#include <stdio.h>
#include "main.h"
#include "chorus.h"
int main(void) {
  chorus_init();
  unsigned d,cv,a,r,fb;
  while(scanf("%u %u %u %u %u",&d,&cv,&a,&r,&fb)==5){
    lfo_rate_pot=0; lfo_amt_pot=0;feedback_pot=0;delay_pot=0;
    chorus_params_typedef p={d,cv,a,r,fb};
    for(int i=1;i<=1024;i++){
      chorus_control_tick(&p);
      if(i==1||i==2||i==16||i==64||i==256||i==1024)
        printf("%d %.9g %.9g %.9g %.9g\n",i,lfo_rate_pot,lfo_amt_pot,feedback_pot,delay_pot);
    }
  }
  return feof(stdin)?0:2;
}
'''
def source_host(files):
    with tempfile.TemporaryDirectory()as td:
        p=Path(td)
        for n in FILES:(p/n).write_bytes(files[n])
        (p/"main.h").write_text(STUB);(p/"host.c").write_text(HOST)
        subprocess.run(["cc","-std=c11","-O2","-fcommon","-fno-fast-math","-ffp-contract=off",
                        *[n for n in FILES if n.endswith(".c")],"host.c","-lm","-o","host"],cwd=p,check=True,capture_output=True,timeout=90)
        payload="".join(" ".join(map(str,p))+"\n"for p in PROFILES).encode()
        raw=subprocess.check_output([p/"host"],input=payload,timeout=30)
    lines=[line.split()for line in raw.decode().splitlines()]
    if len(lines)!=len(PROFILES)*len(STEPS):raise ValueError("Incomplete source control host")
    return [tuple(f(float(x))for x in row[1:])for row in lines]

def arm_host(data):
    import unicorn as u
    from unicorn import arm_const as a
    if u.__version__!="2.1.4":raise ValueError("Unsupported emulator version")
    _,img=load_payload(data);uc=u.Uc(u.UC_ARCH_ARM,u.UC_MODE_THUMB|u.UC_MODE_MCLASS);uc.ctl_set_cpu_model(a.UC_CPU_ARM_CORTEX_M4)
    uc.mem_map(0x08000000,0x10000,u.UC_PROT_ALL);uc.mem_write(0x08000000,img);uc.mem_protect(0x08000000,0x10000,u.UC_PROT_READ|u.UC_PROT_EXEC)
    uc.mem_map(0x20000000,0x10000,u.UC_PROT_READ|u.UC_PROT_WRITE)
    uc.reg_write(a.UC_ARM_REG_C1_C0_2,0xf<<20);uc.reg_write(a.UC_ARM_REG_FPEXC,0x40000000)
    count=0;maximum=0
    def code(uc,addr,size,_):
        nonlocal count
        if not ENTRY<=addr<END or addr+size>END:raise ValueError("Unexpected executed code")
        count+=1
    def write(uc,access,addr,size,val,_):
        if size!=4 or addr not in GLOBALS:raise ValueError("Unexpected write outside four control globals")
    uc.hook_add(u.UC_HOOK_CODE,code)
    uc.hook_add(u.UC_HOOK_MEM_WRITE,write)
    out=[]
    for p in PROFILES:
        for g in GLOBALS:uc.mem_write(g,b"\0"*4)
        uc.mem_write(PARAM,struct.pack("<5H",*p))
        for step in range(1,max(STEPS)+1):
            count=0
            uc.reg_write(a.UC_ARM_REG_FPSCR,0);uc.reg_write(a.UC_ARM_REG_SP,0x2000fff0)
            uc.reg_write(a.UC_ARM_REG_LR,RETURN|1);uc.reg_write(a.UC_ARM_REG_R0,PARAM)
            uc.emu_start(ENTRY|1,RETURN,count=200)
            if uc.reg_read(a.UC_ARM_REG_PC)!=RETURN or not 0<count<200:raise ValueError("Control function did not safely return")
            maximum=max(maximum,count)
            if step in STEPS:out.append(tuple(struct.unpack("<f",uc.mem_read(g,4))[0]for g in GLOBALS))
    return out,maximum

def reference(files,delay_coeff,mode):
    table=struct.unpack("<1024f",initializer(files["float_expo_table.c"].decode(),"float_expo_table","f",1024)[0])
    rows=[]
    for delay,cv,amount,rate,fb in PROFILES:
        # Exact finite binary32 operations; archive contains fused multiply-add/subtract.
        vals=[0.]*4
        params=(table[rate],table[amount],float(fb),float(min(1023,max(0,delay+(cv-1900)*.75))))
        gain=(75.,14999.,1/1024,1/1024)
        alphas=(f(.03),f(.03),f(.03),delay_coeff)
        for step in range(1,max(STEPS)+1):
            for i in range(4):
                diff=f(params[i]*gain[i]-vals[i])if mode=="fused"else f(f(params[i]*gain[i])-vals[i])
                vals[i]=f(diff*alphas[i]+vals[i])if mode=="fused"else f(f(diff*alphas[i])+vals[i])
            if step in STEPS:rows.append(tuple(vals))
    return rows

def measure(directory):
    files=pinned(directory);extra=exact(directory);elf=files["CHORUS_2024.elf"]
    if elf!=extra["chorus_G431.elf"]:raise ValueError("Archived ELF duplicate differs")
    _,image=load_payload(elf)
    alpha=struct.unpack_from("<f",image,0x20c4)[0]
    if bits(alpha)!=bits(.01)or b"delay_pot += (((delay_input) / 1024.0f) - delay_pot) * 0.5f;"not in files["chorus.c"]:
        raise ValueError("Original source/ELF delay coefficient discrepancy changed")
    a,maxi=arm_host(elf)
    if (a,maxi)!=arm_host(elf):raise ValueError("Archived control repeat differs")
    s=source_host(files);e=reference(files,alpha,"fused");c=reference(files,f(.5),"separate")
    rows=[]
    for (p,n),aa,ss,ee,cc in zip(((p,n)for p in PROFILES for n in STEPS),a,s,e,c):
        rows.append({"profile":p,"control_updates":n,"ELF":aa,"source_host":ss,"ELF_fused_reference":ee,"source_reference":cc,
                     "ELF_reference_exact":[bits(v)==bits(w)for v,w in zip(aa,ee)],"source_reference_exact":[bits(v)==bits(w)for v,w in zip(ss,cc)],
                     "source_vs_ELF_exact":[bits(v)==bits(w)for v,w in zip(ss,aa)]})
    return {"scope":"CHORUS_archived_Cortex_M4_control_function_vs_separate_original_source_host",
            "archive_ELF_sha256":sha256(elf).hexdigest(),"delay_source_coefficient":.5,"delay_ELF_coefficient":alpha,
            "delay_ELF_literal_address":0x080020c4,"probes":["rate","amount","feedback","delay"],"rows":rows,
            "ELF_reference_exact_scalars":sum(sum(r["ELF_reference_exact"])for r in rows),
            "source_reference_exact_scalars":sum(sum(r["source_reference_exact"])for r in rows),
            "source_vs_ELF_exact_scalars":sum(sum(r["source_vs_ELF_exact"])for r in rows),
            "source_vs_ELF_delay_mismatches":sum(not r["source_vs_ELF_exact"][-1]for r in rows),
            "max_source_vs_ELF_delay_difference":max(abs(r["ELF"][-1]-r["source_host"][-1])for r in rows),
            "max_instructions_observed":maxi,"whole_ELF_main_executed":False,
            "source_to_binary_reproducibility_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
