"""Bounded actual archived ROOM sandbox signal chain and independent reference."""
import argparse
import json
import math
import struct
import sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_super_room_intake import pinned
from scripts.check_super_room_arm_init import machine,ENTRY as INIT,END as INIT_END,RETURN,STACK,RING,MGR,TIMES
from scripts.check_super_room_arm_lfo import reference as lfo_reference
from scripts.check_super_room_arm_svf import init_coefficients,update
from scripts.check_super_room_elf_tables import initializer
from scripts.check_super_chorus_signal_host import f,bits

TICK=0x08003100
END=0x08003254
LFO=0x20000218
HP=0x2000030c
LP=0x200002c4
SIZE=0x20000208
FBP=0x2000020c
FB=0x20000048
MAX=0x2000004c
NOISE=0x200002e4
SMOOTH=0x200002a0
N=15000
FREQS=(2.2,1.1,5.4,4.1)
# Synthetic fixed conditioned control states, not claimed as ADC knob snapshots.
PROFILES=(("impulse",.5,-.25,.1,.3,18000),("pulse",.85,-.7,.2,.45,18000),
          ("zero_size",0.,0.,.05,.2,2048))

def input_sample(kind,i):
    if kind=="impulse":return 1500. if i==0 else 0.
    if kind=="pulse":return f(((i*197)%2001-1000)*.5) if i<4096 else 0.
    return 100. if i%127==0 else 0.

class Reference:
    def __init__(self,table,times,size,feedback,hp,lp):
        self.table=table;self.times=times
        self.size=f(size);self.feedback_pot=f(feedback)
        self.ring=[0]*N;self.idx=0;self.wr=0
        self.lfos=[(0,0.,0,0,0)for _ in FREQS]
        self.hp=(0.,)*5+init_coefficients(250.,.8,"archived")
        self.lp=(0.,)*5+init_coefficients(2500.,.8,"archived")
        self.hp=self.hp[:6]+(f(hp),self.hp[7]);self.lp=self.lp[:6]+(f(lp),self.lp[7])
        self.feedback=0.;self.maximum=0.;self.smooth=0.
    def allpass(self,delay,signal,mod):
        step=f(delay*32.);frac=f(step*mod)
        if frac<0 or frac>N:raise ValueError("Unexpected test-domain delay guard")
        ip=int(frac);j=(self.wr+ip)%N;k=int(f(self.wr+step))%N
        a,b=self.ring[j],self.ring[(j+1)%N]
        v=f((b-a)*f(frac-ip)+a)
        stored=f(signal-v*.5);out=f(stored*.5+v)
        if not -32768<=int(stored)<=32767:raise ValueError("Synthetic stored input exceeds signed16 range")
        self.ring[self.wr]=int(stored);self.writes.append((self.wr,int(stored)&0xffff));self.wr=k
        return out
    def tick(self,x,noise):
        self.writes=[]
        self.lfos=[lfo_reference(self.table,state[3],freq,1)for state,freq in zip(self.lfos,FREQS)]
        self.smooth=f(f(noise-self.smooth)*f(.01)+self.smooth)
        amt=f(self.size*f(.005));self.wr=self.idx;self.idx=(self.idx-1)%N
        for delay in self.times[:4]:x=self.allpass(delay,x,self.size)
        x=f(x+self.feedback)
        x=self.allpass(self.times[4],x,f(self.size-self.lfos[0][1]*amt))
        x=self.allpass(self.times[5],x,self.size)
        x=self.allpass(self.times[6],x,f(self.size-self.lfos[1][1]*amt))
        self.hp=update(x,self.hp,"archived");self.lp=update(self.hp[1],self.lp,"archived")
        val=self.lp[0];self.feedback=f(val*self.feedback_pot)
        out=min(2047.,max(-2047.,val));self.maximum=max(self.maximum,out)
        return out
    def record(self,out):
        return (struct.pack("<4fhh",out,self.feedback,self.maximum,self.smooth,self.wr,self.idx)+
                struct.pack("<16f",*(self.hp+self.lp))+
                b"".join(struct.pack("<H2xfII",*v[:4])for v in self.lfos)+
                b"".join(struct.pack("<HH",*w)for w in self.writes))

def evaluate(elf,table,profile,control_events=None,expo=None):
    import unicorn as u
    from unicorn import arm_const as a
    kind,size,fb,hp,lp,frames=profile;uc=machine(elf)
    control_events=control_events or {}
    dynamic=bool(control_events)
    if dynamic and (expo is None or len(expo)!=1024):raise ValueError("Missing exact exponential lookup")
    pots=[0.,0.,f(fb),f(size)]
    param=0x20009000
    times=struct.unpack("<7f",uc.mem_read(TIMES,28))
    uc.reg_write(a.UC_ARM_REG_SP,STACK);uc.reg_write(a.UC_ARM_REG_LR,RETURN|1);uc.reg_write(a.UC_ARM_REG_FPSCR,0)
    uc.emu_start(INIT|1,RETURN,count=500)
    if uc.reg_read(a.UC_ARM_REG_PC)!=RETURN:raise ValueError("Archived init did not return")
    for addr,val in ((SIZE,size),(FBP,fb),(HP+24,hp),(LP+24,lp)):uc.mem_write(addr,bits(val))
    ref=Reference(table,times,size,fb,hp,lp)
    ranges=((TICK,END),(0x080002b4,0x08000306),(0x08000310,0x0800032a),
            (0x08003020,0x080030fa),(0x08000264,0x0800029a),(0x080002a4,0x080002aa),(0x080002ac,0x080002b2))
    if dynamic:ranges+=((0x08000970,0x08000a58),(0x0800029c,0x080002a2))
    control_count=0;control_matches=0;control_active=False
    count=0;maximum=0;ringwrites=[];hist=sha256();expected_hist=sha256();matches=0;clip=0;peak=0.;diffs=[]
    def code(uc,addr,n,_):
        nonlocal count
        if not any(l<=addr and addr+n<=h for l,h in ranges):raise ValueError("Unexpected sandbox code")
        count+=1
    def write(uc,access,addr,n,val,_):
        if RING<=addr<RING+N*2:
            if n!=2 or (addr-RING)%2:raise ValueError("Unaligned ring write")
            ringwrites.append(((addr-RING)//2,val&0xffff))
        elif STACK-128<=addr<STACK:pass
        elif control_active and n==4 and addr in (0x20000258,0x20000210,FBP,SIZE,HP+24,LP+24):pass
        elif n==4 and addr in {FB,MAX,SMOOTH}:pass
        elif n==2 and addr in {MGR+6,MGR+8}:pass
        elif any((n==2 and addr==LFO+16*k) or (n==4 and addr in {LFO+16*k+j for j in (4,8,12)})for k in range(4)):pass
        elif n==4 and any(addr in {base+j for j in (0,4,8,12,16)}for base in (HP,LP)):pass
        else:raise ValueError(f"Unexpected sandbox write {addr:x} {n}")
    uc.hook_add(u.UC_HOOK_CODE,code);uc.hook_add(u.UC_HOOK_MEM_WRITE,write)
    for i in range(frames):
        if i in control_events:
            raw=control_events[i]
            if len(raw)!=4 or any(not 0<=q<=1023 for q in raw):raise ValueError("Invalid original ADC domain")
            uc.mem_write(param,struct.pack("<4H",*raw))
            uc.reg_write(a.UC_ARM_REG_SP,STACK);uc.reg_write(a.UC_ARM_REG_LR,RETURN|1);uc.reg_write(a.UC_ARM_REG_FPSCR,0)
            uc.reg_write(a.UC_ARM_REG_R0,param)
            control_active=True;ringwrites.clear();count=0
            uc.emu_start(0x08000971,RETURN,count=200)
            control_active=False
            if uc.reg_read(a.UC_ARM_REG_PC)!=RETURN or uc.reg_read(a.UC_ARM_REG_SP)!=STACK or ringwrites:raise ValueError("Control did not return cleanly")
            hp_raw,lp_raw,fb_raw,size_raw=raw
            a0,b0,c0,d0=pots
            a0=f(f(expo[hp_raw]-a0)*f(.03)+a0)
            b0=min(f(.9999),f(f(expo[lp_raw]*f(1.05)-b0)*f(.03)+b0))
            c0=f(f(fb_raw*f(-1/1024)-c0)*f(.03)+c0)
            d0=f(f(expo[int(f(size_raw*f(.9)))+102]-d0)*f(.001)+d0)
            pots=[a0,b0,c0,d0];ref.size=d0;ref.feedback_pot=c0
            ref.hp=ref.hp[:6]+(f(a0*f(.7)),ref.hp[7]);ref.lp=ref.lp[:6]+(b0,ref.lp[7])
            control_count+=1
            current=b"".join(bytes(uc.mem_read(addr,4))for addr in (0x20000258,0x20000210,FBP,SIZE,HP+24,LP+24))
            expected=struct.pack("<6f",*pots,ref.hp[6],ref.lp[6])
            control_matches+=current==expected
        x=input_sample(kind,i);noise=f(((i*53)%101-50)/64)
        uc.mem_write(NOISE,bits(noise));ringwrites.clear();count=0
        uc.reg_write(a.UC_ARM_REG_SP,STACK);uc.reg_write(a.UC_ARM_REG_LR,RETURN|1);uc.reg_write(a.UC_ARM_REG_FPSCR,0)
        uc.reg_write(a.UC_ARM_REG_S0,struct.unpack("<I",bits(x))[0])
        uc.emu_start(TICK|1,RETURN,count=1500)
        if uc.reg_read(a.UC_ARM_REG_PC)!=RETURN or uc.reg_read(a.UC_ARM_REG_SP)!=STACK or not 0<count<1500:
            raise ValueError("Sandbox signal did not safely return")
        maximum=max(maximum,count)
        out=struct.unpack("<f",struct.pack("<I",uc.reg_read(a.UC_ARM_REG_S0)))[0]
        vals=[struct.unpack("<f",uc.mem_read(addr,4))[0]for addr in (FB,MAX,SMOOTH)]
        arr=struct.pack("<4f",out,*vals)+bytes(uc.mem_read(MGR+6,4))+bytes(uc.mem_read(HP,32))+bytes(uc.mem_read(LP,32))+bytes(uc.mem_read(LFO,64))+b"".join(struct.pack("<HH",*w)for w in ringwrites)
        want=ref.tick(x,noise);record=ref.record(want)
        if dynamic:
            arr+=b"".join(bytes(uc.mem_read(addr,4))for addr in (0x20000258,0x20000210,FBP,SIZE))
            record+=struct.pack("<4f",*pots)
        hist.update(arr);expected_hist.update(record);matches+=arr==record
        clip+=abs(out)==2047.;peak=max(peak,abs(out))
        if arr!=record and len(diffs)<5:
            diffs.append({"frame":i,"output":out,"reference_output":want,"different_byte_offsets":[j for j,(a,b)in enumerate(zip(arr,record))if a!=b][:40],"actual_ring_writes":ringwrites.copy(),"reference_ring_writes":ref.writes.copy()})
        if not math.isfinite(out):raise ValueError("Non-finite scoped output")
    ring_actual=bytes(uc.mem_read(RING,N*2));ring_expected=struct.pack("<15000h",*ref.ring)
    result={"profile":profile,"frames":frames,"exact_frames":matches,"trace_sha256":hist.hexdigest(),"reference_trace_sha256":expected_hist.hexdigest(),
            "ring_exact":ring_actual==ring_expected,"ring_sha256":sha256(ring_actual).hexdigest(),"reference_ring_sha256":sha256(ring_expected).hexdigest(),
            "clip_samples":clip,"peak_output_counts":peak,"max_instructions":maximum,"first_differences":diffs}
    if dynamic:result.update(control_updates=control_count,exact_control_updates=control_matches)
    return result

def measure(directory):
    d=pinned(directory);elf=d["ROOM_2024.elf"]
    if elf!=d["Debug-ROOM_2024.elf"]:raise ValueError("Duplicate archive differs")
    table=struct.unpack("<1024H",initializer(d["big_sine_wave.h"].decode(),"sine_10b","H")[0])
    rows=[evaluate(elf,table,p)for p in PROFILES]
    return {"scope":"ROOM_archived_Cortex_M4_sandbox_signal_chain_fixed_conditioned_controls",
            "ELF_sha256":sha256(elf).hexdigest(),"emulator":"Unicorn 2.1.4 Cortex-M4","rows":rows,
            "frames":sum(r["frames"]for r in rows),"exact_frames":sum(r["exact_frames"]for r in rows),
            "all_final_rings_exact":all(r["ring_exact"]for r in rows),"full_firmware_booted":False,
            "actual_ADC_DAC_or_realtime_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
