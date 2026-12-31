"""Re-run exact original MIT-style table generator with documented host compatibility flags."""
import argparse,json,re,subprocess,sys
from hashlib import sha256
from tempfile import TemporaryDirectory
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_digilfo_intake import pinned,HASHES
FLAGS=["-std=c++17","-D__int64=long long","-include","cmath","-include","cstdint"]

def parse(text):
    arrays={}
    for name,body in re.findall(r'(\w+Table)\[\] = \{(.*?)\};',text,re.S):
        if name in arrays or re.sub(r'[\d,\s]','',body):raise ValueError("Malformed original numeric table")
        arrays[name]=[int(x)for x in re.findall(r'\d+',body)]
    if {k:len(v)for k,v in arrays.items()}!={"SineTable":513,"FreqMapTable":615,"LEDMapTable":256}:raise ValueError("Original table count differs")
    return arrays

def measure(directory):
    files=pinned(directory);expected=files["firmware/DigiLFO/numtables.h"].decode().replace("\r\n","\n")
    actual_tables=parse(expected)
    version=subprocess.check_output(["g++","--version"],text=True,timeout=15).splitlines()[0]
    with TemporaryDirectory()as tmp:
        d=Path(tmp);src=d/"MakeLookupTables.cpp";hdr=d/"MakeLookupTables.h"
        src.write_bytes(files["firmware/MakeLookupTables/MakeLookupTables.cpp"]);hdr.write_bytes(files["firmware/MakeLookupTables/MakeLookupTables.h"])
        raw=subprocess.run(["g++","-std=c++17",str(src),"-o",str(d/"raw")],capture_output=True,timeout=60)
        if raw.returncode==0:raise ValueError("Original uncompensated host compiler unexpectedly succeeds")
        results=[]
        for i in (1,2):
            binpath=d/("generator"+str(i))
            subprocess.run(["g++",*FLAGS,str(src),"-o",str(binpath)],capture_output=True,check=True,timeout=60)
            results.append(subprocess.check_output([str(binpath)],text=True,timeout=30).replace("\r\n","\n"))
        if src.read_bytes()!=files["firmware/MakeLookupTables/MakeLookupTables.cpp"] or hdr.read_bytes()!=files["firmware/MakeLookupTables/MakeLookupTables.h"]:raise ValueError("Original generator changed")
    if results[0]!=expected or results[1]!=expected:raise ValueError("Historical generated header differs after newline normalization")
    observed=parse(results[0]);stats={}
    for k,v in actual_tables.items():
        y=observed[k];stats[k]={"entries":len(v),"exact_entries":sum(a==b for a,b in zip(v,y)),
             "minimum":min(v),"maximum":max(v),"first":v[0],"last":v[-1],"nondecreasing":all(a<=b for a,b in zip(v,v[1:]))}
    return {"scope":"exact_original_DigiLFO_table_generator_host_compatibility_reconstruction_only","compiler":version,
            "author_visual_studio_2019_build_verified":False,"raw_host_compile_exit":raw.returncode,
            "host_compatibility_flags":FLAGS,"original_CPP_sha256":HASHES["firmware/MakeLookupTables/MakeLookupTables.cpp"],
            "original_header_sha256":HASHES["firmware/DigiLFO/numtables.h"],"newline_normalized_header_sha256":sha256(expected.encode()).hexdigest(),
            "independent_generated_header_repeats_equal_original_normalized":True,"table_stats":stats,
            "integer_comparisons":sum(len(v)for v in observed.values()),"all_original_integer_entries_exact":True,
            "original_source_changed":False,"AVR_firmware_execution_verified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory),sort_keys=True,separators=(",",":"),allow_nan=False))
