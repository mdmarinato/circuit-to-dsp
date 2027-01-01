"""Compare original C initializers with exact archived ELF objects, no MCU execution."""
import argparse
import json
import re
import struct
import sys
from hashlib import sha256
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_super_chorus_intake import pinned,ASSETS,elf_header

def elf_object(data,name,expected_size):
    elf_header(data)
    off=struct.unpack_from("<I",data,32)[0]
    width,count,stridx=struct.unpack_from("<HHH",data,46)
    if width!=40 or not 0<stridx<count or off+count*width>len(data):
        raise ValueError("Invalid ELF section table")
    sections=[struct.unpack_from("<10I",data,off+i*width)for i in range(count)]
    def section_bytes(i):
        if not 0<=i<count:raise ValueError("Invalid section index")
        s=sections[i]
        if s[1]==8 or s[4]+s[5]>len(data):raise ValueError("No bounded file bytes")
        return data[s[4]:s[4]+s[5]]
    def string(table,index):
        if index>=len(table):raise ValueError("Invalid string index")
        end=table.find(b"\0",index)
        if end<0:raise ValueError("Unterminated ELF string")
        return table[index:end].decode("ascii")
    names=section_bytes(stridx);matches=[]
    for i,s in enumerate(sections):
        if s[1]!=2:continue
        if s[9]!=16 or s[5]%16:raise ValueError("Unsupported ELF symbol table")
        syms=section_bytes(i);strings=section_bytes(s[6])
        for idx in range(0,len(syms),16):
            n,val,size,info,other,sec=struct.unpack_from("<IIIBBH",syms,idx)
            if string(strings,n)==name:
                if info&15!=1 or size!=expected_size or sec>=count:
                    raise ValueError("Unexpected table symbol type/size")
                target=sections[sec];start=val-target[3];payload=section_bytes(sec)
                if start<0 or start+size>len(payload)or string(names,target[0])!=".rodata":
                    raise ValueError("Unexpected or unbounded read-only object")
                matches.append((payload[start:start+size],val,target[4]+start,size))
    if len(matches)!=1:raise ValueError("Original ELF symbol identity ambiguous")
    return matches[0]

def initializer(text,name,fmt,length):
    m=re.findall(r"\b"+name+r"\s*\[(\d+)\]\s*=\s*\{([^}]+)\}",text,re.S)
    if len(m)!=1 or int(m[0][0])!=length:raise ValueError("Original array declaration differs")
    vals=[float(x.strip())if fmt=="f"else int(x.strip())for x in m[0][1].strip().rstrip(",").split(",")]
    explicit=len(vals)
    if explicit>length:raise ValueError("Too many initializers")
    vals+=[0]*(length-explicit)
    return struct.pack("<"+fmt*length,*vals),explicit

def measure(directory):
    f=pinned(directory);elf=f["CHORUS_2024.elf"];rows=[]
    for name,path,fmt,width in (("sine_10b","big_sine_wave.h","H",2),("float_expo_table","float_expo_table.c","f",4)):
        expected,explicit=initializer(f[path].decode(),name,fmt,1024)
        actual,addr,offset,size=elf_object(elf,name,1024*width)
        if actual!=expected:raise ValueError("Original input table bytes differ from archived ELF")
        mutant=bytearray(elf);mutant[offset+size-1]^=1
        if elf_object(bytes(mutant),name,1024*width)[0]==expected:raise ValueError("Mutated ELF table escaped")
        values=struct.unpack("<"+fmt*1024,actual)
        rows.append({"symbol":name,"source_file":path,"virtual_address":addr,"file_offset":offset,"whole_object_bytes":size,
                     "declared_elements":1024,"explicit_initializers":explicit,"implicit_zero_count":1024-explicit,
                     "exact_equal_elements":1024,"source_packed_sha256":sha256(expected).hexdigest(),"ELF_object_sha256":sha256(actual).hexdigest(),
                     "last_four_values":values[-4:],"zero_based_indices_of_zero_entries":[i for i,v in enumerate(values)if v==0],
                     "mutated_ELF_byte_detected":True})
    try:elf_object(elf[:52],"sine_10b",2048)
    except ValueError:truncated=True
    else:raise ValueError("Truncated ELF accepted")
    return {"scope":"CHORUS_exact_archived_ELF_RODATA_and_C_initializer_tables", "tables":rows,
            "source_sha256":{k:ASSETS[k]["sha256"]for k in ("big_sine_wave.h","float_expo_table.c","CHORUS_2024.elf")},
            "truncated_ELF_refused":truncated,"firmware_executed_or_flashed":False,
            "source_to_binary_whole_firmware_reproducibility_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
