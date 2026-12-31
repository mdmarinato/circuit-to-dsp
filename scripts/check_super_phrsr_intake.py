"""Pinned PHRSR hardware revision 7 and selected firmware identity; never execute ELF."""
import argparse,json,struct,sys
from hashlib import sha1,sha256
from http.server import HTTPServer
from pathlib import Path
from threading import Thread
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_super_scanner_intake import Quiet,call,REVISION
HASHES={
    "ROOT-README.md": "dbf939f3ab56530f294809c5b8628ff82728e0cd8f7bb26f9e06b449c5464927",
    "PRODUCTION-README.md": "b73b49967df23d9fa4b02aa2ef76d7831ee2740d893edc7149ab190437d20f7a",
    "PHRSR_REV7_SCHEMATIC.pdf": "42a107b601f144e3c04926ad46885e2f87c7e17ee9fbfe29ad9bda4570223ee3",
    "PHRSR_REV7_PANEL.ai": "e03d8109cd3876ce35f40d43ddf4c00b2688d5fe101773b0783929cc10dcb94e",
    "diptrace/PHRSR_2021_V7.dch": "35b3761cb9f4b875adcdaf536d7af8abdd03ba862ee415ed2a0e733e1bce315e",
    "diptrace/PHRSR_2021_V7.dip": "daddbf7fb56f1f00ae3a406836354452d618eaa477e6bd2d323b27ec4b14b997",
    "diptrace/PHRSR_2022_PANEL.dip": "35b4b9ab3e048ef8d10335cf8c73c0bc451d0babd499374bf1a5131a68c45195",
    "jlcpcb/PHRSR_2021_V7_JLCBOM.csv": "633aafdb06af479905b1f225b40d0809a1fdebc33a03e50fb6bd032f17da5771",
    "jlcpcb/PHRSR_2021_V7_JLCXY.csv": "2b828afc2ec2a51f9043378717547b70424163e5aaf75ff5b5257540f9f3bc8f",
    "jlcpcb/PHRSR_2021_V7_gerber.zip": "63ea7c7d983caa7ff4e9b0665b03c95aac92ab3bb81d96384e98d702705de2db",
    "jlcpcb/PHRSR_2022_PANEL_gerber.zip": "b221f9c939bc4ea488f5fdfc2d68bc1d624a3fcf40e16a2cd57905df533b15ca",
    "jlcpcb/PHRSR_2023_PANEL_NOBORDER_gerber.zip": "8ee1dec0649202ff037b67a92bf5f3688476b7402b5412c437c577d82b6698a0",
    "firmware/README.md": "185ded6f006e6f91ae1ade96cc7b5c6edc8471baa117c282cb27477e05cec228",
    "firmware/PHRSR_2024.elf": "54353d87e0b147baec83bfc8398b87ea329a3834c2d5e4178acd4d654069a268",
    "firmware/PHRSR_V4/Core/Src/main.c": "fb8305e5a1513035a0de48ef83736e0de2b627e8bf512dfc9dd3515016d1915f",
    "firmware/PHRSR_V4/Core/Inc/pin_map.h": "d0c3d2ea8bcb9d8df48fabc50ada9a4371394bf540432dcf019f8dfbaee4edb7",
    "firmware/PHRSR_V4/PHRSR_V4.ioc": "0b2c9d730c4dfb0713ac192b5d1012e7314e86a9c1c2fd111673cd001861cc3a"
}
GIT_HASHES={
    "ROOT-README.md": "b05ae761e296bba052034462941c490e2274c830",
    "PRODUCTION-README.md": "0cfe99c94ca79fe70f6aa490b67c786773b4c377",
    "PHRSR_REV7_SCHEMATIC.pdf": "307cf6ec5dd3fd29df1fe3e3fe719e09e9f9fecf",
    "PHRSR_REV7_PANEL.ai": "a3fd7a2388d94313b82ad2427c3b8fe73dfe2dcb",
    "diptrace/PHRSR_2021_V7.dch": "b586fdc0ba83502c8130214b38869b6b2d16d708",
    "diptrace/PHRSR_2021_V7.dip": "0a8220b36bd2cae72eb030dbe5210ebca8beba44",
    "diptrace/PHRSR_2022_PANEL.dip": "67c512416c1eb43d7cf40a492b85245e48b5fbaf",
    "jlcpcb/PHRSR_2021_V7_JLCBOM.csv": "c07b691bcdd17568e4f034dfbb8f54f52644c3b2",
    "jlcpcb/PHRSR_2021_V7_JLCXY.csv": "af87b9a63d9d29e74ce3411c1b96db8123ca4f57",
    "jlcpcb/PHRSR_2021_V7_gerber.zip": "576a49b7b3d75ed29ba72c00c1713f556d308aaf",
    "jlcpcb/PHRSR_2022_PANEL_gerber.zip": "20f2da368d08ed068954f05392e0aec3731bf629",
    "jlcpcb/PHRSR_2023_PANEL_NOBORDER_gerber.zip": "a7f5b354b81b6540a2f5e08d63fdd2069b544033",
    "firmware/README.md": "e13a1523a595cb3575f7757c34b350491fa7626d",
    "firmware/PHRSR_2024.elf": "58aa5ad9d1a44b15e714d9b729b21250d2df5547",
    "firmware/PHRSR_V4/Core/Src/main.c": "f656de4f3054b9ae3fe00eb82bc2413493344f81",
    "firmware/PHRSR_V4/Core/Inc/pin_map.h": "b75d5f911d218924bf969740cd1c048ccf8ab5e4",
    "firmware/PHRSR_V4/PHRSR_V4.ioc": "bb3c4c4ca8bf594c3a4c1c489e53ac41a9d28bc2"
}

def pinned(directory):
    out={}
    for name,expected in HASHES.items():
        p=Path(directory)/name
        if p.is_symlink()or not p.is_file():raise ValueError("Missing pinned original: "+name)
        data=p.read_bytes()
        if sha256(data).hexdigest()!=expected or sha1(f"blob {len(data)}\0".encode()+data).hexdigest()!=GIT_HASHES[name]:
            raise ValueError("Pinned source differs: "+name)
        out[name]=data
    if not all(b"[CC0]"in out[n]for n in ("ROOT-README.md","PRODUCTION-README.md")) or b"The most intuitive sequencer"not in out["PRODUCTION-README.md"]:
        raise ValueError("Author license/scope differs")
    return out

def elf_header(data):
    if len(data)<52 or data[:7]!=b"\x7fELF\x01\x01\x01":raise ValueError("Not little-endian ELF32")
    typ,machine,version=struct.unpack_from("<HHI",data,16)
    if (typ,machine,version)!=(2,40,1):raise ValueError("Not an ARM executable ELF")
    return {"class_bits":32,"byte_order":"little","type":"ET_EXEC","machine":"ARM"}

def measure(directory):
    files=pinned(directory)
    source=files["diptrace/PHRSR_2021_V7.dch"];pdf=files["PHRSR_REV7_SCHEMATIC.pdf"]
    elf=elf_header(files["firmware/PHRSR_2024.elf"])
    ioc=files["firmware/PHRSR_V4/PHRSR_V4.ioc"]
    bom=files["jlcpcb/PHRSR_2021_V7_JLCBOM.csv"]
    if b"STM32F334K8,U2"not in bom or b"Mcu.UserName=STM32F334K4Tx"not in ioc or b"ProjectManager.DeviceId=STM32F334K4Tx"not in ioc:
        raise ValueError("Original BOM/project target distinction changed")
    try:elf_header(b"\x00"+files["firmware/PHRSR_2024.elf"][1:52])
    except ValueError:negative=True
    else:raise ValueError("Invalid ELF magic escaped")
    with HTTPServer(("127.0.0.1",0),Quiet)as server:
        t=Thread(target=server.serve_forever,daemon=True);t.start()
        try:
            native={route:call(server.server_address,route,source,"application/octet-stream")for route in ("/circuit-graph","/convert")}
            routes=("/circuit-graph","/schematic-review?page=1","/schematic-review?page=2","/convert")
            author_pdf={route:call(server.server_address,route,pdf,"application/pdf")for route in routes}
        finally:server.shutdown();t.join()
    if any(x["http"]==200 for x in native.values()) or author_pdf["/convert"]["http"]==200:
        raise ValueError("Unqualified source unexpectedly converted")
    return {"scope":"original_PHRSR_revision_7_hardware_and_selected_firmware_identity_intake",
            "source_revision":REVISION,"source_sha256":HASHES,"source_git_blob_sha1":GIT_HASHES,
            "author_license":"CC0","native":native,"author_pdf":author_pdf,
            "hardware_BOM_target":"STM32F334K8","firmware_project_config_target":"STM32F334K4Tx",
            "firmware_source_directory_revision_label":"PHRSR_V4","firmware_ELF_filename":"PHRSR_2024.elf",
            "firmware_ELF_header":elf,"invalid_elf_header_refused":negative,
            "firmware_executed_or_flashed":False,"firmware_complete_source_archive_qualified":False,
            "source_to_binary_reproducibility_qualified":False,"native_pin_net_export_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
