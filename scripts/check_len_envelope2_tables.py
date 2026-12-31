"""Execute the exact original desktop table generator, not AVR firmware.

The original Visual Studio translation unit relies on transitive standard
library includes. Explicit compiler preincludes provide those declarations
on this host without changing the original generator or tables. Verify
every table value against the exact pinned author header; no new table
is substituted or redistributed.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_envelope2_intake import pinned,HASHES

GEN="firmware/MakeLookupTables/MakeLookupTables.cpp"
HEADER="firmware/MakeLookupTables/MakeLookupTables.h"
TABLES="firmware/Envelope2/numtables.h"
NAMES=("TimeInputMap","LogAttackMap","LogDecayMap","LEDMap")
LENGTHS=(1024,1025,1025,256)
BITS=(32,16,16,8)


def inventory(raw):
    text=raw.decode("ascii")
    result={}
    for name,length,bits in zip(NAMES,LENGTHS,BITS):
        pattern=rf"const PROGMEM uint{bits}_t {name}Table\[\]\s*=\s*\{{([^}}]+)\}};"
        matches=re.findall(pattern,text)
        if len(matches)!=1:raise ValueError("Expected exactly one original table: "+name)
        tokens=[v.strip() for v in matches[0].split(",") if v.strip()]
        if len(tokens)!=length or any(not v.isdecimal() for v in tokens):raise ValueError("Exact table size/syntax differs.")
        values=list(map(int,tokens))
        if any(v>=1<<bits for v in values):raise ValueError("Table value exceeds declared integer width.")
        result[name]=values
    return result


def measure(directory):
    files=pinned(directory);cxx=shutil.which("c++")
    if not cxx:raise ValueError("C++ toolchain unavailable.")
    with TemporaryDirectory(prefix="c2d-envelope2-tables-") as tmp:
        root=Path(tmp)
        for name in (GEN,HEADER):(root/Path(name).name).write_bytes(files[name])
        executable=root/"generator"
        # Explicit standard header declarations, no source rewrite.
        cmd=[cxx,"-std=c++17","-O2","-include","cmath","-include","algorithm","-include","cstdint",
             str(root/Path(GEN).name),"-o",str(executable)]
        subprocess.run(cmd,check=True,capture_output=True,timeout=45)
        output=subprocess.check_output([str(executable)],timeout=15)
        second=subprocess.check_output([str(executable)],timeout=15)
        if output!=second:raise ValueError("Generator repeat identity differs.")
        for name in (GEN,HEADER):
            if (root/Path(name).name).read_bytes()!=files[name]:raise ValueError("Original generator bytes changed.")
    ref,actual=inventory(files[TABLES]),inventory(output)
    rows=[]
    for name in NAMES:
        diff=[i for i,(a,b) in enumerate(zip(ref[name],actual[name])) if a!=b]
        rows.append({"name":name,"values":len(ref[name]),"equal_values":len(ref[name])-len(diff),
                     "mismatch_indices":diff,"first":ref[name][0],"last":ref[name][-1],
                     "minimum":min(ref[name]),"maximum":max(ref[name]),"exact_values_match":not diff})
    return {"scope":"actual_original_desktop_lookup_generator_diagnostic_only",
            "generator_source_sha256":HASHES[GEN],"generator_header_sha256":HASHES[HEADER],
            "original_table_header_sha256":HASHES[TABLES],"actual_generated_sha256":sha256(output).hexdigest(),
            "original_after_crlf_normalization_sha256":sha256(files[TABLES].replace(b"\r\n",b"\n")).hexdigest(),
            "byte_identity_after_crlf_normalization":output==files[TABLES].replace(b"\r\n",b"\n"),
            "compiler":subprocess.check_output([cxx,"--version"],text=True).splitlines()[0],
            "explicit_standard_header_preincludes":["cmath","algorithm","cstdint"],"repeat_exact":True,
            "rows":rows,"exact_table_values_match":all(v["exact_values_match"] for v in rows),
            "AVR_firmware_compiled":False,"hardware_timing_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory),sort_keys=True,separators=(",",":"),allow_nan=False))
