"""Pinned original legacy Noise/S&H source and actual empty export refusal."""
import argparse,json,os,re,subprocess,sys
from collections import Counter
from hashlib import sha1,sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_mixer1_intake import REVISION

HASHES={
    "README.md": "a82842a0abb30fa65253e4eaf37246e6007c1f34f98f7b23622194c558ff642a",
    "Main.sch": "903ca269eaaa1803a04dad7076e5157e4b57ac75aec9bd61f03e84ae81ea7f76",
    "PanelMisc.sch": "96d586d2ee53699270771a3c65b28836dc93ada6f226c1d42b930d5a495ea4f9",
    "Noise-SH.sch": "f17ceee7c550d6df975272053c2ac446f7e8e6620efba1b9f9c755ce101ace68",
    "Noise-SH.lib": "7c965ff6b8639b081680a7673fcfb3ae8aee8355bc3ac725919004f50cc979f6",
    "Noise-SH.dcm": "3edaf78b25030c04a69963a154a9b5ce1c45ff102dafa2dd42228ecf049608b3",
    "Noise-SH.pro": "a4cbdd3071246d47c0c0541b34579691771a9ef34d2dd68db2253bcbc7d35378",
    "Noise-SH-BOM.csv": "1e3fd990fa80be1b17bfe182d5a9b5beafd8973b634404d6121bbc481cbd6e74",
    "Noise-SH.kicad_pcb": "9d838341e6b229423c2627f5a94a26f619cf8f0f54a7181baa88bd303ae3d839",
    "sym-lib-table": "55702fffc9ae60b17107843e0e9f9b8e06a5dd474458e3c2396bc2bb63efb0fa",
    "fp-lib-table": "bf5217c2d31b46fc2b0fdd562ae6d9395b08abf805c7911f651d7375aa39570b",
    "schematic.pdf": "cbee28fef1c2ea7568ef9c4dfd6d8b5719afa956d6b7bfb608af711ea9bb4578",
    "layout-guide.pdf": "9661aff473d02637768125a31add8046e564888601a88404e26fe923349600fe"
}
GIT_HASHES={
    "README.md": "8ef134d4dbfb4aafb11d0840839f80ede27988c2",
    "Main.sch": "dc310111b15af329f34ef83a5d2d7f468c0f3d2d",
    "PanelMisc.sch": "193e55d538b367a91ad05036ad53e44fb262d142",
    "Noise-SH.sch": "2764658aba1a7b89f0f69984c7ffe0dfeff0bad1",
    "Noise-SH.lib": "8e9cc467ad9a52b0cb7c160b58e511c54183f7ce",
    "Noise-SH.dcm": "5f3ed79b79731d3d1ca39cfaa9a2dda60617b802",
    "Noise-SH.pro": "a414ec4821f8b87260363156ce01adc28795d509",
    "Noise-SH-BOM.csv": "91105b35c0490952e8dc7a88c74f6bfe4e9373c9",
    "Noise-SH.kicad_pcb": "8f01d0c94ab7d39f9dac337f59b964514a90f27f",
    "sym-lib-table": "2ed9d62c834117352d310a4b16066f0268ca6e1a",
    "fp-lib-table": "21da79e2b1072805fa93fbbbe12d9d1b968021ed",
    "schematic.pdf": "be6ad35bf601d98b0f78e194105a0d7d4c17fe08",
    "layout-guide.pdf": "1c0a6e78c1d742ac694cedeb490e23d61241f9cc"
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
    if b"Creative Commons Attribution-ShareAlike 4.0 International License" not in files["README.md"] or b"just a guide showing how I placed" not in files["README.md"]:
        raise ValueError("Original licensing/placement guide boundary differs.")
    return files


def inventory(files):
    root=files["Noise-SH.sch"].decode()
    children=re.findall(r'^F1 "([^"]+\.sch)"',root,re.M)
    if children!=["PanelMisc.sch","Main.sch"] or any(b"$Sheet" in files[n] for n in children):
        raise ValueError("Exact legacy child closure differs.")
    definitions=set(re.findall(r'^DEF (\S+)',files["Noise-SH.lib"].decode(),re.M))
    rows=[]
    for sheet in children:
        s=files[sheet].decode()
        for block in re.findall(r'^\$Comp\s*\n(.*?)^\$EndComp',s,re.M|re.S):
            symbol,ref=re.search(r'^L (\S+) (\S+)',block,re.M).groups()
            unit=int(re.search(r'^U (\d+)',block,re.M)[1])
            value=re.search(r'^F 1 "([^"]*)"',block,re.M)[1]
            rows.append({"sheet":sheet,"symbol":symbol,"reference":ref,"unit":unit,"value":value})
    external=Counter(v["symbol"] for v in rows if not v["symbol"].startswith("Noise-SH:"))
    local_missing={v["symbol"].split(":",1)[1]for v in rows if v["symbol"].startswith("Noise-SH:")}-definitions
    nonpower=[v for v in rows if not v["reference"].startswith("#")]
    if len(rows)!=123 or len({v["reference"]for v in nonpower})!=71 or len(nonpower)!=78 or local_missing or external!={"power:+12VA":4,"power:-12VA":2}:
        raise ValueError("Original legacy component declaration population differs.")
    if len({(v["reference"],v["unit"])for v in nonpower})!=len(nonpower):
        raise ValueError("Unexpected duplicate original component unit.")
    return {"reachable_sheet_names":["Noise-SH.sch",*children],"literal_component_unit_blocks":len(rows),
            "unique_non_power_refs":len({v["reference"]for v in nonpower}),"power_symbol_blocks":123-len(nonpower),
            "local_symbol_definitions":len(definitions),"missing_locally_named_symbols":sorted(local_missing),
            "external_power_symbol_references":dict(external),"literal_inventory_not_connectivity":True,"rows":rows}


def cad_export(files,alias=False):
    src={n:v for n,v in files.items()if n.endswith((".sch",".lib",".dcm",".pro")) or n=="sym-lib-table"}
    with TemporaryDirectory() as tmp:
        d=Path(tmp);env=dict(os.environ)
        for n,v in src.items():(d/n).write_bytes(v)
        if alias:(d/"Noise-SH-cache.lib").write_bytes(files["Noise-SH.lib"])
        for key in ("XDG_CACHE_HOME","XDG_CONFIG_HOME","XDG_DATA_HOME"):
            (d/key).mkdir();env[key]=str(d/key)
        proc=subprocess.run(["kicad-cli","sch","export","netlist","--format","kicadxml","-o","out.xml","Noise-SH.sch"],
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
    for observation in (original,alias):
        if observation.get("exit_code")!=0 or observation.get("sheets")!=3 or observation.get("components")!=0 or observation.get("net_count")!=0:
            raise ValueError("Legacy export observation differs; review rather than assert stale refusal.")
    return {"scope":"pinned_original_legacy_noise_SH_source_inventory_and_empty_export_refusal","source_revision":REVISION,
            "source_sha256":HASHES,"source_git_blob_sha1":GIT_HASHES,"literal_legacy_inventory":inv,
            "original_CAD":original,"exact_local_library_alias_diagnostic":alias,
            "author_PCB_is_placement_guide_only":True,"source_license":"CC BY-SA 4.0",
            "external_power_symbols_not_exact_author_bound":True,"local_footprint_library_not_electrical_export_recreated":True,
            "source_certified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory),sort_keys=True,separators=(",",":"),allow_nan=False))
