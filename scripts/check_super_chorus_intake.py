"""Pinned CHORUS Rev1 design files and selected firmware identities; no ELF execution."""
import argparse
import json
import struct
import sys
from hashlib import sha1,sha256
from http.server import HTTPServer
from pathlib import Path
from threading import Thread

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_super_scanner_intake import Quiet,call,REVISION

ASSETS={'CHORUS_2024.elf': {'git_blob_sha1': 'afff037fbd3ca2c0690511423f113379c07dbb0a',
                     'path': 'Production Modules/CHORUS/firmware/CHORUS_2024.elf',
                     'sha256': 'b54fbf09b5ce7fe0001ba79f34114f11e2f81a7738ecd92e869bba0f20477ef2'},
 'PRODUCTION-README.md': {'git_blob_sha1': '0cfe99c94ca79fe70f6aa490b67c786773b4c377',
                          'path': 'Production Modules/README.md',
                          'sha256': 'b73b49967df23d9fa4b02aa2ef76d7831ee2740d893edc7149ab190437d20f7a'},
 'ROOT-README.md': {'git_blob_sha1': 'b05ae761e296bba052034462941c490e2274c830',
                    'path': 'README.md',
                    'sha256': 'dbf939f3ab56530f294809c5b8628ff82728e0cd8f7bb26f9e06b449c5464927'},
 'adc.c': {'git_blob_sha1': '759dd85a1fdec3e4d489448634ca1997bf91951a',
           'path': 'Production Modules/CHORUS/firmware/chorus_G431/Core/Src/adc.c',
           'sha256': 'a5882f8045b0d309bcd7351cc9b62b779c4496e0182ff47f8d2d0ded3b37c552'},
 'big_sine_wave.h': {'git_blob_sha1': '8073b8a84197ff22c6aac6094efb1ea6c22d7133',
                     'path': 'Production Modules/CHORUS/firmware/chorus_G431/Core/Inc/big_sine_wave.h',
                     'sha256': '854c9134e246844e2edc7810c082da69f46ef5bf4eb3cf6b1df77a03b9974366'},
 'c_filters.c': {'git_blob_sha1': 'dc758ee3ce8d6358692ee1c6058004f56c1e42d9',
                 'path': 'Production Modules/CHORUS/firmware/chorus_G431/Core/Src/c_filters.c',
                 'sha256': '08a1829d2db6c54231412c9c0bba17c4f0c94c7acffdc1914f49311b0ca7dc5a'},
 'c_filters.h': {'git_blob_sha1': '65f6dd5edb0046883045d750ad91d280b6f4c902',
                 'path': 'Production Modules/CHORUS/firmware/chorus_G431/Core/Inc/c_filters.h',
                 'sha256': 'a89fe3a2f96595e63255ab456498f2bea32ff180f15f72e9c3e63f9198090c8d'},
 'chorus.c': {'git_blob_sha1': 'eb2a939b80c00f7689277ef5f4a256c97bf6b02e',
              'path': 'Production Modules/CHORUS/firmware/chorus_G431/Core/Src/chorus.c',
              'sha256': '88e658c4e7ec8ad12c1da31473349da58b4b5ef866ae711bd66defdd0dbf6562'},
 'chorus.h': {'git_blob_sha1': 'c0e459785baaab0c52c5bfe00f48cfc62910b49e',
              'path': 'Production Modules/CHORUS/firmware/chorus_G431/Core/Inc/chorus.h',
              'sha256': '4baf150ec2fa8be6462a44ab991c56e2291931d75111785ab006d65d48608ec8'},
 'chorus_G431.ioc': {'git_blob_sha1': '89085409aa88a77364d08128f6f8cee8816fe3ec',
                     'path': 'Production Modules/CHORUS/firmware/chorus_G431/chorus_G431.ioc',
                     'sha256': '044dc44dbc9b12e0adc4796581fe8013e73026a431a4bc0feda28342d20984c1'},
 'chorus_REV1.dch': {'git_blob_sha1': 'cedc1deb997a9ff0bc7d556cf0999032c8e979e0',
                     'path': 'Production Modules/CHORUS/diptrace/chorus_REV1.dch',
                     'sha256': 'f0289c04c5a6b6cdec057f5a02152321544a06796cd3cc4e053d495780f018f1'},
 'chorus_REV1.dip': {'git_blob_sha1': '2578b5b1d98b75cddc6403734de3aa2ee1332d1a',
                     'path': 'Production Modules/CHORUS/diptrace/chorus_REV1.dip',
                     'sha256': 'a26b8788eb7f0bfed74bc24c1ce1f112164e6bf1a088e33044c4ea75e19cb39f'},
 'chorus_REV1_JLCBOM.csv': {'git_blob_sha1': '8b103f0718744ba318f8b2a6186c72b734c4b22b',
                            'path': 'Production Modules/CHORUS/jlcpcb/chorus_REV1_JLCBOM.csv',
                            'sha256': '2d0cb98f81250fe2b50b9bf907e35c2e1cd6c283a6ba47fb9e72d2c1efb3bd6b'},
 'chorus_REV1_JLCXY.csv': {'git_blob_sha1': '6080086542a7a004e996d0da08139f322599b8f6',
                           'path': 'Production Modules/CHORUS/jlcpcb/chorus_REV1_JLCXY.csv',
                           'sha256': '0f9e39b608cd567e0d2e601661f781e15a9e8524600a4f43fb8575ba497bb484'},
 'chorus_REV1_gerber.zip': {'git_blob_sha1': '11fed10c6a1842f7a3a063ebf6a3214065ae886a',
                            'path': 'Production Modules/CHORUS/jlcpcb/chorus_REV1_gerber.zip',
                            'sha256': '6d0f138f54811537c7a03a1d572acf002319ba26fc75e00b4b959fd3dca4a1f4'},
 'dac.c': {'git_blob_sha1': '7dd2a5c0232ed0d6d5fad93c4efd48074c03d9c3',
           'path': 'Production Modules/CHORUS/firmware/chorus_G431/Core/Src/dac.c',
           'sha256': '538814ce7ba206cf3f3a5af696f14e2d0ab045a29daa0571117a831c4fbf8897'},
 'dynamic_smooth.c': {'git_blob_sha1': '5a7115919785bef94ab72c1002cd6bb83533a8ac',
                      'path': 'Production Modules/CHORUS/firmware/chorus_G431/Core/Src/dynamic_smooth.c',
                      'sha256': '0a95c9881d397b78996bc7f67655a08dc10ce5ca29fad1f250d1b0f31ba136ad'},
 'dynamic_smooth.h': {'git_blob_sha1': 'f9bcb45fdd21a7354abf51c254a6a6edd9149ffe',
                      'path': 'Production Modules/CHORUS/firmware/chorus_G431/Core/Inc/dynamic_smooth.h',
                      'sha256': '80a4f6ac0805d7151d9af25468366c7bfa89974a62e86fb68b29819b6ef4c5b1'},
 'float_expo_table.c': {'git_blob_sha1': 'bc1528e081587f92306390f2f8a409d4233eaf6c',
                        'path': 'Production Modules/CHORUS/firmware/chorus_G431/Core/Src/float_expo_table.c',
                        'sha256': 'd12b2b96d6778482c7f36345bf68002c27fdcd8898be94dd7be7ed67a183b343'},
 'float_expo_table.h': {'git_blob_sha1': '4b5b7bf971a89fb121a05618dad10921fe13c3bc',
                        'path': 'Production Modules/CHORUS/firmware/chorus_G431/Core/Inc/float_expo_table.h',
                        'sha256': 'cbcb5121056a99a842a82c9e4fe8e90d464485540a96ac498ac624e86b29d7dd'},
 'lerp.c': {'git_blob_sha1': 'd0a4765b314b368a24c61fe911ecf32ad1f36d3d',
            'path': 'Production Modules/CHORUS/firmware/chorus_G431/Core/Src/lerp.c',
            'sha256': '43c0c42bcd6597620718abc1947b7821f1384f3cbcf7cbf5cff6c667d4757717'},
 'lerp.h': {'git_blob_sha1': 'eacfb70c2ef1212f2bbd637e8bdee341196df5d5',
            'path': 'Production Modules/CHORUS/firmware/chorus_G431/Core/Inc/lerp.h',
            'sha256': 'a52f1ef82da5bacc22c4569decdc55129f07215e8ecfc0495ae7c71a19b35c6b'},
 'main.c': {'git_blob_sha1': '3618f136a09e74c7d63b0317d9d3839a2e7c05dc',
            'path': 'Production Modules/CHORUS/firmware/chorus_G431/Core/Src/main.c',
            'sha256': '82d80be56232135fcd56d26ad94ff02155aeecea755440543f66d84a39a0b843'},
 'main.h': {'git_blob_sha1': '16dc666da2c57850aaf025e1e3c028a50303ce09',
            'path': 'Production Modules/CHORUS/firmware/chorus_G431/Core/Inc/main.h',
            'sha256': '5a98fc74ed023530f845ebf6aa52880a43b7420fb484a66b78da3304da26905e'},
 'stm32g4xx_hal_conf.h': {'git_blob_sha1': 'ccf3fe3786300ce30ee5d3b9056ec7f7646ca073',
                          'path': 'Production Modules/CHORUS/firmware/chorus_G431/Core/Inc/stm32g4xx_hal_conf.h',
                          'sha256': 'a8ef02e4ea8fc26df80f7db1b6beac008bc6b8b35f3a811d3158585238b8bb60'},
 'stm32g4xx_it.c': {'git_blob_sha1': 'af41ffe55822b0b6a02be86a44d39f1a66dcd77c',
                    'path': 'Production Modules/CHORUS/firmware/chorus_G431/Core/Src/stm32g4xx_it.c',
                    'sha256': '8424f70b9a951ee798a715c3e0de91a6f722a8f074da4bd7e1ca6d3222b9456a'},
 'super_filters.cpp': {'git_blob_sha1': 'd0ba63bb3d6f91e35d1fe85d2dc2bd7a66a3d067',
                       'path': 'Production Modules/CHORUS/firmware/chorus_G431/Core/Src/super_filters.cpp',
                       'sha256': '8c1f962e695408a2394c269567f8f0d541186da0341f1e135f303aee46b2ca8a'},
 'super_filters.h': {'git_blob_sha1': 'a1de080f39142b2ce4fac230b656c34f79e6eb9d',
                     'path': 'Production Modules/CHORUS/firmware/chorus_G431/Core/Inc/super_filters.h',
                     'sha256': 'dbfcb73ac019c72c3fb5ab569cf118cf726c14c6f7e014af4406b51d2dc20071'},
 'tim.c': {'git_blob_sha1': '27caefe416565ce745b1f1512261e93bdb343a7d',
           'path': 'Production Modules/CHORUS/firmware/chorus_G431/Core/Src/tim.c',
           'sha256': '08df0c6a0a3d1c7cab3c5acf40eb85440ed64db131e5325877d454fa7032d1be'}}

def pinned(directory):
    out={}
    for name,asset in ASSETS.items():
        p=Path(directory)/name
        if p.is_symlink() or not p.is_file():raise ValueError("Missing pinned original: "+name)
        data=p.read_bytes()
        if sha256(data).hexdigest()!=asset["sha256"] or sha1(f"blob {len(data)}\0".encode()+data).hexdigest()!=asset["git_blob_sha1"]:
            raise ValueError("Pinned source differs: "+name)
        out[name]=data
    if not all(b"[CC0]"in out[n]for n in ("ROOT-README.md","PRODUCTION-README.md")):
        raise ValueError("Original author license differs")
    return out

def elf_header(data):
    if len(data)<52 or data[:7]!=b"\x7fELF\x01\x01\x01":raise ValueError("Not little-endian ELF32")
    typ,machine,version,entry,phoff,shoff,flags=struct.unpack_from("<HHIIIII",data,16)
    if (typ,machine,version)!=(2,40,1) or not flags & 0x400 or flags>>24!=5 or not entry&1:
        raise ValueError("Expected ARM EABI5 hard-float Thumb executable")
    return {"class_bits":32,"byte_order":"little","machine":"ARM","type":"ET_EXEC","entry_hex":hex(entry),"flags_hex":hex(flags)}

def measure(directory):
    files=pinned(directory);schem=files["chorus_REV1.dch"]
    if not schem.startswith(b"\x07DTSCH") or not files["chorus_REV1.dip"].startswith(b"\x07DTBOARD"):
        raise ValueError("Original DipTrace headers differ")
    if b"STM32G431KBU3,U4"not in files["chorus_REV1_JLCBOM.csv"] or b"Mcu.UserName=STM32G431KBUx"not in files["chorus_G431.ioc"]:
        raise ValueError("Original target information differs")
    with HTTPServer(("127.0.0.1",0),Quiet)as server:
        t=Thread(target=server.serve_forever,daemon=True);t.start()
        try:native={r:call(server.server_address,r,schem,"application/octet-stream")for r in ("/circuit-graph","/convert")}
        finally:server.shutdown();t.join()
    if any(x["http"]!=415 for x in native.values()):raise ValueError("Expected unsupported native-file refusal")
    return {"scope":"original_Super_Synthesis_CHORUS_Rev1_hardware_and_selected_firmware_intake",
            "source_revision":REVISION,"source_assets":ASSETS,"author_design_license":"CC0",
            "native":native,"original_pdf_present_in_selected_revision":False,
            "hardware_BOM_target":"STM32G431KBU3","firmware_project_config_target":"STM32G431KBUx",
            "firmware_ELF_header":elf_header(files["CHORUS_2024.elf"]),
            "firmware_executed_or_flashed":False,"firmware_complete_source_archive_qualified":False,
            "source_to_binary_reproducibility_qualified":False,"native_pin_net_export_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
