"""Pinned original Dual Envelope2 source intake, without inferred behavior."""
import argparse
from hashlib import sha1,sha256
import json
import os
import re
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from circuit2dsp.native_hierarchy_source import verify_hierarchy_dependencies
from circuit2dsp.native_pcb_pair import compare_schematic_pcb
from circuit2vult.kicad_hierarchy import inspect_hierarchy_with_coverage
from scripts.check_len_mixer1_intake import anonymous_pads,review_xml,REVISION
from scripts.check_len_mixer2_intake import pinless_inventory

HASHES={
    "Envelope2-BOM.csv": "5c4448b26cd8f0cf0fdda42b1d75d6f191311f013352ae1402803c3e61cb851b",
    "Envelope2.kicad_pcb": "d6fd87fb2e366363e870dac1ed683bc94b76a6865f2c73fb8a46e60caa5565ec",
    "Envelope2.kicad_pro": "df5dcda08b019931c20fe3fe8529eef9db6f50add8818b3fb94f6c1a673bb936",
    "Envelope2.kicad_sch": "1f62fae758fe7c5e9e3817e72b5cdc0f364c0664ea39ed36d3c1ce3a998f69f4",
    "Main.kicad_sch": "8c4aaa32008268fb1dcd296fdc53c3c52c8c34d57101d75b62db9a44eebd0502",
    "PanelPower.kicad_sch": "dce537a3c6b64e52f8b3f2c23a5a7e94a72ced6a866e4b89aaca2d8f9a31889b",
    "README.md": "6392b9decb1d6902c9ef54380668a7503b39a36e6344d5a9d2f6d426b57c0a3f",
    "firmware/Envelope2/Envelope2.ino": "6fb9dd96f10138083c0dba3d45c89d76eef3e600e6a41bdf9f35d6d73afe727f",
    "firmware/Envelope2/TimedTask.h": "2c8cdcbc4b9fc8d1838c6bd1102ad8083ae23a519b35a0bc3a4ed1d4aaba2b0e",
    "firmware/Envelope2/numtables.h": "9903f18bffb1729b932c17d8436925bee0eb8a66576b14c7157d70e239968d70",
    "firmware/MakeLookupTables/MakeLookupTables.cpp": "cacec77a0f79f50927077991fc4da83d82ba6cd988f56e47c914af086e06885e",
    "firmware/MakeLookupTables/MakeLookupTables.h": "759ad5ffd36d7f171b524b1fd4aa906c1804a939d5388c2139a347c621268bd4",
    "firmware/MakeLookupTables/MakeLookupTables.sln": "161a43fc39b86f3194fd0a551fd170697645591e5ce5fdaf5083d60ce7256ff3",
    "firmware/MakeLookupTables/MakeLookupTables.vcxproj": "992dace56c96c64a972dffc5317450f041ef3bc336f52a94700ef4fa5fd5baf4",
    "firmware/MakeLookupTables/MakeLookupTables.vcxproj.filters": "f33edc14c71c91a054620a7219864482b95fb111ecac59258df59163991e7cc9",
    "schematic.pdf": "dd57edb866b7a2f63525729b18b4b2d6e7b02df356c2545b4055db0397e3b554"
}
GIT_HASHES={
    "Envelope2-BOM.csv": "715f9f93ec8b394cc71862be8a5b37005259ecac",
    "Envelope2.kicad_pcb": "f1f2cffc0d0d918b74faa03a7e9aa137a2a5328a",
    "Envelope2.kicad_pro": "fa02404d1cdb46dda636cd5ae31d92abbce5a816",
    "Envelope2.kicad_sch": "221a484a011ad67d78a86e474101006414b7d333",
    "Main.kicad_sch": "3f62adbd2feaafb74f13ee947abbc93d843b181e",
    "PanelPower.kicad_sch": "4eeea3b57c1bec6db115ac5e399ac8ab2b359583",
    "README.md": "78911a073ecad327b86242dec037db298ad6fadc",
    "firmware/Envelope2/Envelope2.ino": "7c20de21f95d1d3bd47f490d82b47dbf944ba85d",
    "firmware/Envelope2/TimedTask.h": "7384da0f405b8670ac6135d22eb154ec5cf2fba6",
    "firmware/Envelope2/numtables.h": "7934717dc5e13f8f9084a8a2497c8eb97bc58447",
    "firmware/MakeLookupTables/MakeLookupTables.cpp": "9ff9bbf1b8f926828763193e917ca79bf46ee4a9",
    "firmware/MakeLookupTables/MakeLookupTables.h": "6358d2fb92cc10d0bc873ad9947f341c67c7ed4d",
    "firmware/MakeLookupTables/MakeLookupTables.sln": "5e4d26e33d079175616a70a36a8542fa81ba2dc7",
    "firmware/MakeLookupTables/MakeLookupTables.vcxproj": "dbef96d381b5ea4705cb80902c85f90946235c27",
    "firmware/MakeLookupTables/MakeLookupTables.vcxproj.filters": "2a7c0a1b18bace6319b564940440d8ee162c2c72",
    "schematic.pdf": "1a0ee38b30c11da44fcac473b7176b397fcc9507"
}

def pinned(directory):
    files={}
    for name,digest in HASHES.items():
        p=Path(directory)/name
        if p.is_symlink() or not p.is_file():raise ValueError("Missing pinned source: "+name)
        b=p.read_bytes()
        if sha256(b).hexdigest()!=digest or sha1(f"blob {len(b)}\0".encode()+b).hexdigest()!=GIT_HASHES[name]:
            raise ValueError("Exact original source differs: "+name)
        files[name]=b
    if b"Creative Commons Attribution 4.0 International License" not in files["README.md"]:
        raise ValueError("Author license absent.")
    firmware=files["firmware/Envelope2/Envelope2.ino"]
    if b"Copyright 2022 Len Popp" not in firmware or b"Permission is hereby granted" not in firmware:
        raise ValueError("Original firmware license notice absent.")
    return files


def export_xml(files):
    sources={n:b for n,b in files.items() if n.endswith(".kicad_sch")}
    with TemporaryDirectory() as tmp:
        p=Path(tmp)
        for name,b in sources.items():(p/name).write_bytes(b)
        env=dict(os.environ)
        for k in ("XDG_CACHE_HOME","XDG_CONFIG_HOME","XDG_DATA_HOME"):
            q=p/k;q.mkdir();env[k]=str(q)
        result=subprocess.run(["kicad-cli","sch","export","netlist","--format","kicadxml",
             "-o","fresh.xml","Envelope2.kicad_sch"],cwd=p,env=env,capture_output=True,check=True,timeout=60)
        if any((p/name).read_bytes()!=b for name,b in sources.items()):raise ValueError("CAD modified source.")
        return (p/"fresh.xml").read_bytes(),(result.stdout+result.stderr).decode(errors="replace").strip()


def measure(directory):
    files=pinned(directory)
    closure=verify_hierarchy_dependencies({n:b for n,b in files.items() if n.endswith(".kicad_sch")},
                                           "Envelope2.kicad_sch")
    xml,diagnostic=export_xml(files)
    try:
        _,coverage=inspect_hierarchy_with_coverage(xml);strict={"status":"observed","coverage":coverage}
    except ValueError as e:strict={"status":"refused","reason":str(e)}
    try:board={"status":"observed","result":compare_schematic_pcb(xml,files["Envelope2.kicad_pcb"])}
    except ValueError as e:board={"status":"refused","reason":str(e)}
    try:anonymous={"status":"observed","inventory":anonymous_pads(files["Envelope2.kicad_pcb"])}
    except ValueError as e:anonymous={"status":"refused","reason":str(e)}
    sketch=files["firmware/Envelope2/Envelope2.ino"].decode("ascii")
    includes=re.findall(r'^#include\s+([<"][^>"\r\n]+[>"])',sketch,re.MULTILINE)
    if includes != ["<SPI.h>", '"TimedTask.h"', '"numtables.h"']:
        raise ValueError("Original firmware include list differs.")
    return {"scope":"pinned_original_dual_Envelope2_hierarchy_intake_not_certified","source_revision":REVISION,
            "source_sha256":HASHES,"source_git_blob_sha1":GIT_HASHES,"native_dependencies":closure,
            "cad_export_diagnostic":diagnostic,"review_XML_sha256":sha256(xml).hexdigest(),
            "literal_unique_contact_inventory":review_xml(xml),"pinless_components":pinless_inventory(xml),
            "strict_schematic":strict,"strict_board":board,"anonymous_board_pads":anonymous,
             "firmware":{"runtime_target":"ATmega328P per original author notes","sketch_includes":includes,
                        "local_runtime_headers":["TimedTask.h","numtables.h"],"external_Arduino_SPI_required":True,
                        "firmware_license_notice_observed":True,"firmware_compiled":False,"hardware_emulated":False},
            "source_certified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),indent=2,allow_nan=False))
