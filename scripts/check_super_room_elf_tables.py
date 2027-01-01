"""Exact ROOM lookup objects and conditional original ten-bit control index mapping."""
import argparse
import json
import re
import struct
import sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_super_room_intake import pinned,ASSETS
from scripts.check_super_chorus_elf_tables import elf_object
from scripts.check_super_chorus_signal_host import f

def initializer(text,name,fmt):
    matches=re.findall(r"\b"+name+r"\s*\[(\d+)\]\s*=\s*\{([^}]+)\}",text,re.S)
    if len(matches)!=1 or int(matches[0][0])!=1024:raise ValueError("Original table declaration differs")
    vals=[float(v.strip().removesuffix("f"))if fmt=="f"else int(v.strip())for v in matches[0][1].strip().rstrip(",").split(",")]
    explicit=len(vals)
    if explicit>1024:raise ValueError("Too many table initializers")
    vals.extend([0]*(1024-explicit))
    return struct.pack("<"+fmt*1024,*vals),explicit

def measure(directory):
    d=pinned(directory);elf=d["ROOM_2024.elf"];rows=[];expo=None
    for name,path,fmt,width in (("sine_10b","big_sine_wave.h","H",2),("float_expo_table","float_expo_table.c","f",4)):
        expected,explicit=initializer(d[path].decode(),name,fmt)
        actual,addr,offset,size=elf_object(elf,name,1024*width)
        if actual!=expected:raise ValueError("Original table/ELF identity differs")
        bad=bytearray(elf);bad[offset+size-1]^=1
        if elf_object(bytes(bad),name,1024*width)[0]==expected:raise ValueError("Table byte mutation escaped")
        v=struct.unpack("<"+fmt*1024,actual)
        if fmt=="f":expo=v
        rows.append({"symbol":name,"source_file":path,"virtual_address":addr,"file_offset":offset,"whole_object_bytes":size,
                     "declared_elements":1024,"explicit_initializers":explicit,"implicit_zero_count":1024-explicit,
                     "source_packed_sha256":sha256(expected).hexdigest(),"ELF_object_sha256":sha256(actual).hexdigest(),
                     "last_four_values":v[-4:],"exact_equal_elements":1024,"mutated_ELF_byte_detected":True})
    s=d["sandbox.c"].decode();adc=d["adc.c"].decode()
    if "#define SIZE_POT_OFFSET 102"not in s or "#define SIZE_POT_SCALE 0.9f"not in s or "ADC_RESOLUTION_10B"not in adc:
        raise ValueError("Original source ten-bit control mapping differs")
    size_index=[int(f(q*f(.9)))+102 for q in range(1024)]
    if not all(0<=q<1024 for q in size_index):raise ValueError("Declared size control exceeds table")
    return {"scope":"ROOM_exact_archived_table_initializers_and_ten_bit_control_index_mapping",
            "source_sha256":{n:ASSETS[n]["sha256"]for n in ("big_sine_wave.h","float_expo_table.c","ROOM_2024.elf","sandbox.c","adc.c")},
            "tables":rows,"zero_expo_indices":[i for i,v in enumerate(expo)if v==0],
            "size_map_index_bounds":[min(size_index),max(size_index)],
            "size_control_raw_codes_mapping_zero":[q for q in range(1024)if expo[size_index[q]]==0],
            "HP_LP_control_raw_codes_mapping_zero":[q for q in range(1024)if expo[q]==0],
            "actual_ADC_knob_range_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
