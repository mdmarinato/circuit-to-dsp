"""Exact duplicate ROOM ELF and separate BIN, plus selected archived listing bytes."""
import argparse
import json
import re
import sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_super_chorus_archive import load_payload
from scripts.check_super_room_intake import pinned,ASSETS
FUNCTIONS={"shared_modulated_allpass":(0x08003020,0x08003100),"sandbox_tick":(0x08003100,0x080032b0)}

def listing_review(text,image):
    all_rows=[]
    for function,(start,end)in FUNCTIONS.items():
        head=f"{start:08x} <{function}>:"
        split=text.split(head,1)
        if len(split)!=2:raise ValueError("Original function absent from archive listing")
        section=re.split(r"^\s*[0-9a-f]{8} <[^>]+>:",split[1],maxsplit=1,flags=re.M)[0]
        rows=[]
        for line in section.splitlines():
            m=re.match(r"^\s*([0-9a-f]+):\s+([0-9a-f]{8}|[0-9a-f]{4}(?:\s+[0-9a-f]{4})?)\s+([.a-z0-9]+)\b",line)
            if not m:continue
            addr=int(m[1],16)
            if not start<=addr<end:continue
            if m[3]==".word":op=int(m[2],16).to_bytes(4,"little")
            elif len(m[2])==8 and " "not in m[2]:raise ValueError("Unreviewed listing data")
            else:op=b"".join(int(x,16).to_bytes(2,"little")for x in m[2].split())
            offset=addr-0x08000000
            if offset<0 or offset+len(op)>len(image)or image[offset:offset+len(op)]!=op:raise ValueError("Archive listing differs from ELF load bytes")
            rows.append({"address":addr,"byte_count":len(op),"opcode_sha256":sha256(op).hexdigest(),"mnemonic":m[3]})
        if not rows or rows[0]["address"]!=start:raise ValueError("Missing selected listing population")
        if rows[-1]["address"]+rows[-1]["byte_count"]!=end:raise ValueError("Incomplete selected function listing")
        all_rows.append({"function":function,"range":[start,end],"rows":rows})
    return all_rows

def measure(directory):
    f=pinned(directory);a=f["ROOM_2024.elf"];b=f["Debug-ROOM_2024.elf"];binary=f["Reverb.bin"]
    headers,img=load_payload(a)
    if a!=b or img==binary:raise ValueError("Archived identity partition differs")
    text=f["Reverb.list"].decode("utf-8")
    rows=listing_review(text,img)
    bad=bytearray(img);bad[FUNCTIONS["shared_modulated_allpass"][0]-0x08000000]^=1
    try:listing_review(text,bytes(bad))
    except ValueError:detected=True
    else:raise ValueError("Listing opcode tamper escaped")
    return {"scope":"ROOM_duplicated_archived_ELF_separate_BIN_and_selected_CCMRAM_labelled_listing",
            "source_sha256":{k:ASSETS[k]["sha256"]for k in ("ROOM_2024.elf","Debug-ROOM_2024.elf","Reverb.bin","Reverb.list")},
            "whole_ELF_bytes":len(a),"whole_ELF_equal":True,"BIN_payload_equal":False,
            "ELF_load_image_bytes":len(img),"ELF_load_image_sha256":sha256(img).hexdigest(),
            "archived_BIN_bytes":len(binary),"archived_BIN_sha256":sha256(binary).hexdigest(),
            "overlapping_different_byte_positions":sum(v!=w for v,w in zip(img,binary)),"program_headers":headers,
            "selected_function_literal_and_instruction_rows":rows,"matched_listing_rows":sum(len(r["rows"])for r in rows),
            "opcode_tamper_detected":detected,"firmware_executed_or_flashed":False,
            "source_to_binary_reproducibility_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
