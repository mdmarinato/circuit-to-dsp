"""Pinned original legacy digital voltage-controlled LFO source and actual empty export refusal."""
import argparse,json,os,re,subprocess,sys
from collections import Counter
from hashlib import sha1,sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_mixer1_intake import REVISION

HASHES={
    "README.md": "c9d1023377c3bb257576b214e6fc7242ad3198a9f08fb195e59282248bf9815b",
    "LFO-DigiVC.sch": "b67bc8e90d08d579cc9ff42626b2d4eb9910085db6aed0fe0b237e6bc17e5b5c",
    "Main.sch": "6e0fb66ad6aa931f47caa4f4021691156880f79153b47aa76ea16db02b270c2e",
    "LFO-DigiVC.lib": "aa568dd3c7edb8d45359aac5880ccac63f36ccfb531ea8503e0ca9d1a2b0c71d",
    "LFO-DigiVC.dcm": "3edaf78b25030c04a69963a154a9b5ce1c45ff102dafa2dd42228ecf049608b3",
    "LFO-DigiVC.pro": "5eb1fb22a7bfa129e7c593d7a0a7bafed33a82229a0725ab0e98719928219d83",
    "LFO-DigiVC.kicad_pcb": "f78e8462394ee39499e1d56d20334a4e18d72fe8a7ee3699a8efcba0ee8fc3d2",
    "LFO-DigiVC-BOM.csv": "c45958f02018ea617799fa16ad2d1450c9fbf0023a0c42600773ef7bc167d2c0",
    "fp-lib-table": "d605ba25b00d21477cfbfe7f6de1c2799be4a2dc0157a6d551c3b7ddbf1d2c0d",
    "sym-lib-table": "b773d8abbd552ceb3dba2b5538fff85b8122c21f20aaefd6b985752b6fce4899",
    "schematic.pdf": "eb31ad875c81add630f28f1179c8cadb21e52a9f16f60a7089645d94feffef20",
    "layout-guide.pdf": "2750107bbb0667ce245d3cb692c956d8451f5d7a180a16485fadcf2bb4857a65",
    "firmware/DigiLFO/DigiLFO.ino": "d69803e6fb1fe029e6efb4f2b946cfd2962120e0d79c2924833f885f4bbb7b75",
    "firmware/DigiLFO/TimedTask.h": "027797d9eb80f652d5612efb032317f67c91b39ddd6a9cef3235320decd454dc",
    "firmware/DigiLFO/numtables.h": "5fafbfeee4c55933abcbcde3506448d1b8a15d47e51a163188835a499847c0dd",
    "firmware/MakeLookupTables/MakeLookupTables.cpp": "73c953118fef40ea2c60c961a467aceaa2b5b757fedf9087b3bd547ea7b0bcb6",
    "firmware/MakeLookupTables/MakeLookupTables.h": "759ad5ffd36d7f171b524b1fd4aa906c1804a939d5388c2139a347c621268bd4"
}
GIT_HASHES={
    "README.md": "fd087b60d2ffa24ed9671ce1c43041c5bbd78079",
    "LFO-DigiVC.sch": "4b7694898736726857a81f760ddf082c2c416696",
    "Main.sch": "201e7af6c78133c97b42973cd58c5195c158cecc",
    "LFO-DigiVC.lib": "b024f3d52637a32e6526eb73732ffeff7f35be40",
    "LFO-DigiVC.dcm": "5f3ed79b79731d3d1ca39cfaa9a2dda60617b802",
    "LFO-DigiVC.pro": "163c8365c16afe738ec9ef8bfca3aa99040191f6",
    "LFO-DigiVC.kicad_pcb": "2b1a0e4818f4b9665020ab52e3dbcfd4b8575341",
    "LFO-DigiVC-BOM.csv": "919a86da4829e0ea2b0a8b8c20a7e3843ca10786",
    "fp-lib-table": "7d04433fcdebf782f7126b1a891d0fe46297578b",
    "sym-lib-table": "1beafc819d18471b452f91e34d672dcfc7193548",
    "schematic.pdf": "a2f42e0c5074e44213a86c205e5bb07c56d82621",
    "layout-guide.pdf": "e97136447683bb57e113c0a56a6b00ea245060fc",
    "firmware/DigiLFO/DigiLFO.ino": "502b9b8c19efad342517c4dd35f9fe88597e0e59",
    "firmware/DigiLFO/TimedTask.h": "f07c9626e6aac0ac39d6e96538b6d9602e79535e",
    "firmware/DigiLFO/numtables.h": "9de32ad7e10b4a3e69c268ec3f4c2953b8baf5f8",
    "firmware/MakeLookupTables/MakeLookupTables.cpp": "2c66a3656cb8aec6c7db8daf20376731287e635a",
    "firmware/MakeLookupTables/MakeLookupTables.h": "6358d2fb92cc10d0bc873ad9947f341c67c7ed4d"
}

def pinned(directory):
    files={}
    for name,digest in HASHES.items():
        p=Path(directory)/name
        if p.is_symlink() or not p.is_file():raise ValueError("Missing exact original asset: "+name)
        raw=p.read_bytes()
        if sha256(raw).hexdigest()!=digest or sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()!=GIT_HASHES[name]:
            raise ValueError("Exact original source differs: "+name)
        files[name]=raw
    if b"Creative Commons Attribution 4.0 International License" not in files["README.md"] or b"just a guide showing how I placed" not in files["README.md"]:
        raise ValueError("Original licensing/placement guide boundary differs.")
    return files


def inventory(files):
    root=files["LFO-DigiVC.sch"].decode()
    children=re.findall(r'^F1 "([^"]+\.sch)"',root,re.M)
    if children!=["Main.sch"] or any(b"$Sheet" in files[n] for n in children):
        raise ValueError("Exact legacy child closure differs.")
    definitions=set(re.findall(r'^DEF (\S+)',files["LFO-DigiVC.lib"].decode(),re.M))
    rows=[]
    for sheet in ["LFO-DigiVC.sch",*children]:
        s=files[sheet].decode()
        for block in re.findall(r'^\$Comp\s*\n(.*?)^\$EndComp',s,re.M|re.S):
            symbol,ref=re.search(r'^L (\S+) (\S+)',block,re.M).groups()
            unit,convert,stamp=re.search(r'^U (\d+) (\d+) (\S+)',block,re.M).groups();unit=int(unit)
            value=re.search(r'^F 1 "([^"]*)"',block,re.M)[1]
            rows.append({"sheet":sheet,"symbol":symbol,"reference":ref,"unit":unit,"stamp":stamp,"value":value})
    external=Counter(v["symbol"] for v in rows if not v["symbol"].startswith("LFO-DigiVC:"))
    local_missing={v["symbol"].split(":",1)[1]for v in rows if v["symbol"].startswith("LFO-DigiVC:")}-definitions
    nonpower=[v for v in rows if not v["reference"].startswith("#")]
    if len(rows)!=110 or len({v["reference"]for v in nonpower})!=58 or len(nonpower)!=63 or local_missing or external!={"Analog_DAC:MCP4821":1,"Analog_DAC:MCP4822":1}:
        raise ValueError("Original legacy component declaration population differs.")
    duplicates=Counter((v["reference"],v["unit"])for v in nonpower)
    if {k:n for k,n in duplicates.items()if n>1}!={("C?",1):2}:
        raise ValueError("Unexpected duplicate original component unit.")
    unannotated=[v for v in nonpower if v["reference"]=="C?"]
    if len({v["stamp"]for v in unannotated})!=2 or any(v["value"]!="100N"for v in unannotated):
        raise ValueError("Original unannotated capacitor declarations differ")
    return {"reachable_sheet_names":["LFO-DigiVC.sch",*children],"literal_component_unit_blocks":len(rows),
            "unique_non_power_refs":len({v["reference"]for v in nonpower}),"power_symbol_blocks":len(rows)-len(nonpower),
            "local_symbol_definitions":len(definitions),"missing_locally_named_symbols":sorted(local_missing),
            "external_DAC_symbol_references":dict(external),"literal_inventory_not_connectivity":True,"unannotated_duplicate_capacitor_declarations":unannotated,"rows":rows}


def cad_export(files,alias=False):
    src={n:v for n,v in files.items()if n.endswith((".sch",".lib",".dcm",".pro")) or n=="sym-lib-table"}
    with TemporaryDirectory() as tmp:
        d=Path(tmp);env=dict(os.environ)
        for n,v in src.items():(d/n).write_bytes(v)
        if alias:(d/"LFO-DigiVC-cache.lib").write_bytes(files["LFO-DigiVC.lib"])
        for key in ("XDG_CACHE_HOME","XDG_CONFIG_HOME","XDG_DATA_HOME"):
            (d/key).mkdir();env[key]=str(d/key)
        proc=subprocess.run(["kicad-cli","sch","export","netlist","--format","kicadxml","-o","out.xml","LFO-DigiVC.sch"],
                            cwd=d,env=env,capture_output=True,timeout=60)
        if any((d/n).read_bytes()!=v for n,v in src.items()):raise ValueError("Original source changed during CAD invocation.")
        out=d/"out.xml"
        if not out.is_file():return {"exit_code":proc.returncode,"export_produced":False,"qualification":"refused"}
        r=ET.fromstring(out.read_bytes())
        return {"exit_code":proc.returncode,"export_produced":True,"tool":r.findtext("design/tool"),
                "sheets":len(r.findall("design/sheet")),"components":len(r.findall("components/comp")),
                "net_count":len(r.findall("nets/net")),"contact_count":len(r.findall("nets/net/node")),
                "qualification":"refused" if not r.findall("components/comp") or not r.findall("nets/net") else "requires_review"}


def measure(directory):
    files=pinned(directory);inv=inventory(files);original=cad_export(files);alias=cad_export(files,True)
    licensed=("firmware/DigiLFO/DigiLFO.ino","firmware/DigiLFO/TimedTask.h","firmware/MakeLookupTables/MakeLookupTables.cpp")
    if any(b"Permission is hereby granted, free of charge"not in files[n]for n in licensed):
        raise ValueError("Original firmware/generator permission notices absent")
    if b"1.8.18"not in files["README.md"]or b"5.1.10-1"not in files["README.md"]or b"Visual Studio 2019"not in files["README.md"]:
        raise ValueError("Original author toolchain notes differ")
    for observation in (original,alias):
        if observation.get("exit_code")!=0 or observation.get("sheets")!=2 or observation.get("components")!=0 or observation.get("net_count")!=0:
            raise ValueError("Legacy export observation differs; review rather than assert stale refusal.")
    return {"scope":"pinned_original_legacy_digiLFO_source_inventory_and_empty_export_refusal","source_revision":REVISION,
            "source_sha256":HASHES,"source_git_blob_sha1":GIT_HASHES,"literal_legacy_inventory":inv,
            "original_CAD":original,"exact_local_library_alias_diagnostic":alias,
            "author_PCB_is_placement_guide_only":True,"source_license":"CC BY 4.0",
            "external_DAC_symbols_not_exact_author_bound":True,"local_footprint_library_not_electrical_export_recreated":True,"original_firmware_and_generator_MIT_style_permission_files":list(licensed),"author_Arduino_IDE_version":"1.8.18","author_KiCad_version":"5.1.10-1","author_optional_table_generator_IDE":"Visual Studio 2019","firmware_compilation_or_execution_qualified":False,
            "source_certified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory),sort_keys=True,separators=(",",":"),allow_nan=False))
