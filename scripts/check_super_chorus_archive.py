"""Original duplicate ELF and binary load-image evidence; listing bytes not execution."""
import argparse
import json
import re
import struct
import sys
from hashlib import sha1,sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_super_chorus_intake import pinned,elf_header

EXTRA={'chorus_G431.bin': {'git_blob_sha1': 'c455783e8d512f39b3611609d3a0111d0f71c8a4',
                     'path': 'Production Modules/CHORUS/firmware/chorus_G431/Debug/chorus_G431.bin',
                     'sha256': '80cb4ed6439fc1abd915a65c7413c9938e525f6ef193a06a2f650909b5e3a255'},
 'chorus_G431.elf': {'git_blob_sha1': 'afff037fbd3ca2c0690511423f113379c07dbb0a',
                     'path': 'Production Modules/CHORUS/firmware/chorus_G431/Debug/chorus_G431.elf',
                     'sha256': 'b54fbf09b5ce7fe0001ba79f34114f11e2f81a7738ecd92e869bba0f20477ef2'},
 'chorus_G431.list': {'git_blob_sha1': '5481fe82f9f4cfaff883dee188ac523f89eca983',
                      'path': 'Production Modules/CHORUS/firmware/chorus_G431/Debug/chorus_G431.list',
                      'sha256': 'f17e69bab3fde23c72bf8ef112a5d639d5bccb874c169738de9298baaa6f8317'},
 'chorus_G431.map': {'git_blob_sha1': 'de6f06a13a0574fae50ceec9dba0185add492f9d',
                     'path': 'Production Modules/CHORUS/firmware/chorus_G431/Debug/chorus_G431.map',
                     'sha256': '5855ebe3e2ba6bc7249b248a6e3f1e2387e7623d63f46d180601f5414d9ed628'},
 'makefile': {'git_blob_sha1': '74cba96ca46afd577300572e9b017cbe5e90142d',
              'path': 'Production Modules/CHORUS/firmware/chorus_G431/Debug/makefile',
              'sha256': '88e0cb1d5d8c22429c611b32c562d09c9a13e370a310a7fc0f42d2c7b8e02e9e'}}
def exact(directory):
    out={}
    for name,a in EXTRA.items():
        p=Path(directory)/name
        if p.is_symlink()or not p.is_file():raise ValueError("Missing original debug asset")
        data=p.read_bytes()
        if sha256(data).hexdigest()!=a["sha256"]or sha1(f"blob {len(data)}\0".encode()+data).hexdigest()!=a["git_blob_sha1"]:
            raise ValueError("Archived debug asset differs")
        out[name]=data
    return out

def load_payload(data):
    elf_header(data);entry,off=struct.unpack_from("<II",data,24);width,n=struct.unpack_from("<HH",data,42)
    if width!=32 or n!=3 or off+width*n>len(data):raise ValueError("Bad ELF program table")
    rows=[];image=bytearray();next_addr=0x08000000
    for i in range(n):
        typ,start,virt,phys,size,mem,flags,align=struct.unpack_from("<8I",data,off+i*width)
        if typ!=1 or start+size>len(data)or size>mem or phys!=next_addr:raise ValueError("Noncontiguous or invalid load segment")
        rows.append({"file_offset":start,"virtual_address":virt,"physical_address":phys,"file_bytes":size,"memory_bytes":mem,"flags":flags,"alignment":align})
        image.extend(data[start:start+size]);next_addr+=size
    if not 0x08000000<=entry<next_addr:raise ValueError("Entry outside load image")
    return rows,bytes(image)

def listing_rows(listing,image):
    # Verify every machine instruction in the original archived lerp function only.
    text=listing.decode("utf-8")
    body=text.split("080023e0 <lerp_int16>:",1)
    if len(body)!=2:raise ValueError("Missing exact function listing")
    body=re.split(r"^\s*[0-9a-f]{8} <[^>]+>:",body[1],maxsplit=1,flags=re.M)[0]
    rows=[]
    for line in body.splitlines():
        m=re.match(r"^\s*([0-9a-f]+):\s+([0-9a-f]{4}(?:\s+[0-9a-f]{4})?)\s+([a-z0-9.]+)\b",line)
        if not m:continue
        addr=int(m[1],16)
        if addr>=0x08002466:continue  # ELF function size excludes alignment NOP.
        opcode=b"".join(int(x,16).to_bytes(2,"little")for x in m[2].split())
        offset=addr-0x08000000
        if offset<0 or image[offset:offset+len(opcode)]!=opcode:raise ValueError("Archived instruction bytes differ")
        rows.append({"address":addr,"byte_count":len(opcode),"opcode_sha256":sha256(opcode).hexdigest(),"mnemonic":m[3]})
    if not rows or rows[0]["address"]!=0x080023e0 or not any(r["mnemonic"]=="vfma.f32"for r in rows):
        raise ValueError("Original fused instruction not witnessed")
    if rows[-1]["address"]+rows[-1]["byte_count"]!=0x08002466:raise ValueError("Unexpected function end")
    return rows

def measure(directory):
    f=pinned(directory);extra=exact(directory)
    a=f["CHORUS_2024.elf"];b=extra["chorus_G431.elf"];raw=extra["chorus_G431.bin"]
    rows,image=load_payload(a)
    if a!=b or image==raw:raise ValueError("Original duplicate ELF / separate BIN identity changed")
    listing=listing_rows(extra["chorus_G431.list"],image)
    tamper=bytearray(image);tamper[listing[0]["address"]-0x08000000]^=1
    try:listing_rows(extra["chorus_G431.list"],bytes(tamper))
    except ValueError:detected=True
    else:raise ValueError("Instruction tamper escaped")
    return {"scope":"CHORUS_archived_exact_duplicate_ELF_BIN_and_lerp_listing","additional_exact_assets":EXTRA,
            "whole_ELF_bytes":len(a),"whole_ELF_equal":True,"BIN_payload_equal":False,
            "archived_BIN_bytes":len(raw),"archived_BIN_sha256":sha256(raw).hexdigest(),
            "overlapping_different_byte_positions":sum(x!=y for x,y in zip(image,raw)),"archived_BIN_length_delta_from_ELF_payload":len(raw)-len(image),
            "earlier_or_fitted_binary_identity_unknown":True,
            "load_image_bytes":len(image),"load_image_sha256":sha256(image).hexdigest(),"program_headers":rows,
            "matched_lerp_instruction_rows":listing,"lerp_instructions_count":len(listing),"fused_multiply_add_observed":True,
            "instruction_tamper_refused":detected,"firmware_executed_or_flashed":False,
            "source_to_binary_reproducibility_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
