"""Pinned ROOM Rev1 hardware and selected firmware intake, no MCU execution."""
import argparse
import json
import sys
from hashlib import sha1,sha256
from http.server import HTTPServer
from pathlib import Path
from threading import Thread
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_super_scanner_intake import Quiet,call,REVISION
from scripts.check_super_chorus_intake import elf_header

ASSETS={'Debug-ROOM_2024.elf': {'git_blob_sha1': '99e1c5ec96f6a293a4dc14792f4bf11dda47fcde',
                         'path': 'Production Modules/ROOM/firmware/Reverb/Debug/ROOM_2024.elf',
                         'sha256': 'e0c332e9e22b134e79a42c6eda3d1b09536fb31605fdf763036e2b6bc945fac2'},
 'PRODUCTION-README.md': {'git_blob_sha1': '0cfe99c94ca79fe70f6aa490b67c786773b4c377',
                          'path': 'Production Modules/README.md',
                          'sha256': 'b73b49967df23d9fa4b02aa2ef76d7831ee2740d893edc7149ab190437d20f7a'},
 'ROOM_2024.elf': {'git_blob_sha1': '99e1c5ec96f6a293a4dc14792f4bf11dda47fcde',
                   'path': 'Production Modules/ROOM/firmware/ROOM_2024.elf',
                   'sha256': 'e0c332e9e22b134e79a42c6eda3d1b09536fb31605fdf763036e2b6bc945fac2'},
 'ROOT-README.md': {'git_blob_sha1': 'b05ae761e296bba052034462941c490e2274c830',
                    'path': 'README.md',
                    'sha256': 'dbf939f3ab56530f294809c5b8628ff82728e0cd8f7bb26f9e06b449c5464927'},
 'Reverb.bin': {'git_blob_sha1': 'fbf3faf7026f9c71d4cb781773b80287478dc6c4',
                'path': 'Production Modules/ROOM/firmware/Reverb/Debug/Reverb.bin',
                'sha256': 'a09fb3f69479087fefdea13c5089920ba1b8e37dfcb511925c8815ce205574ca'},
 'Reverb.ioc': {'git_blob_sha1': '8926f3549fe0a969a4fe6d199ded22e81d4aa0d6',
                'path': 'Production Modules/ROOM/firmware/Reverb/Reverb.ioc',
                'sha256': 'c8cf46b39f79be6ef976ade68444d701bf3319ad3e719e5f5ca2b05078e73eee'},
 'Reverb.list': {'git_blob_sha1': '07fcd61c7bad183c06ee757833c8f88f597ee0f1',
                 'path': 'Production Modules/ROOM/firmware/Reverb/Debug/Reverb.list',
                 'sha256': '49806b455b1b1bb18172f6e4d7f2dae408f3f5dcba83b7b207caf8a16cffbc44'},
 'Reverb.map': {'git_blob_sha1': '53fd6bcd085c0728245a60f7e5eb1d3ec09950a8',
                'path': 'Production Modules/ROOM/firmware/Reverb/Debug/Reverb.map',
                'sha256': 'b267f04179ff50179a263896bb1db275ad55fbc967040423f38e389b6c143ba3'},
 'adc.c': {'git_blob_sha1': '6265e3eec54a949864eaf673b2dbcfa1a79e8f20',
           'path': 'Production Modules/ROOM/firmware/Reverb/Core/Src/adc.c',
           'sha256': '74a18f39642f79a435a0844e30e8b5c029ad64627124817790756f33a0b76c6c'},
 'adc.h': {'git_blob_sha1': '2a7034d77b128e8ea951ce19b55190a2846048f6',
           'path': 'Production Modules/ROOM/firmware/Reverb/Core/Inc/adc.h',
           'sha256': 'ffbf193c856cfab399196328522e6cc917ad6db8f60461bb1e469a185f967558'},
 'big_sine_wave.c': {'git_blob_sha1': '9b6b881451baff1af63296ed97eeb97e2391edc2',
                     'path': 'Production Modules/ROOM/firmware/Reverb/Core/Lib/big_sine_wave.c',
                     'sha256': 'db3519f4525fa2ebc1af12d920e74d0a1fe10af8859703c286b5700b718b1a04'},
 'big_sine_wave.h': {'git_blob_sha1': 'ea618edbf5d81a7130d0834e0795fdacd45a13ed',
                     'path': 'Production Modules/ROOM/firmware/Reverb/Core/Lib/include/big_sine_wave.h',
                     'sha256': 'f0ba7fc00513943da6476a99a027e4083f66b80609836a5a8a957f7bded51244'},
 'c_filters.c': {'git_blob_sha1': '654cd39ad99337f019af33be75b8b97d8cfc9ace',
                 'path': 'Production Modules/ROOM/firmware/Reverb/Core/Lib/c_filters.c',
                 'sha256': '7584b2001f2b7f89f6281d26dd81e62f5c23cbbaf3fd863c1b9cc5566f737972'},
 'c_filters.h': {'git_blob_sha1': '6da0f4b316c6b5170475fbd42a326487eaed3f21',
                 'path': 'Production Modules/ROOM/firmware/Reverb/Core/Lib/include/c_filters.h',
                 'sha256': 'f23e9c773ae6d2ddf1a6f9bbd37dc76d59e80f4e77f149fd8442a097dc80592c'},
 'dac.c': {'git_blob_sha1': '7dd2a5c0232ed0d6d5fad93c4efd48074c03d9c3',
           'path': 'Production Modules/ROOM/firmware/Reverb/Core/Src/dac.c',
           'sha256': '538814ce7ba206cf3f3a5af696f14e2d0ab045a29daa0571117a831c4fbf8897'},
 'delay.c': {'git_blob_sha1': '148b1471c17997b13f2d087eefd6aee03bfa6903',
             'path': 'Production Modules/ROOM/firmware/Reverb/Core/Lib/delay.c',
             'sha256': '0a5b9daa5997c9878b82a0aee9f5c2e96cd8cb027f00c9bd133b06572775b090'},
 'delay.h': {'git_blob_sha1': 'b3c3d1eadcf11566e24d2db62abac3ea6d13941c',
             'path': 'Production Modules/ROOM/firmware/Reverb/Core/Lib/include/delay.h',
             'sha256': '73b41661ea96e7a2e531f6159bf3e9749aac5cff764bc9719e38ec515def8225'},
 'dynamic_smooth.c': {'git_blob_sha1': '5a7115919785bef94ab72c1002cd6bb83533a8ac',
                      'path': 'Production Modules/ROOM/firmware/Reverb/Core/Lib/dynamic_smooth.c',
                      'sha256': '0a95c9881d397b78996bc7f67655a08dc10ce5ca29fad1f250d1b0f31ba136ad'},
 'dynamic_smooth.h': {'git_blob_sha1': 'f9bcb45fdd21a7354abf51c254a6a6edd9149ffe',
                      'path': 'Production Modules/ROOM/firmware/Reverb/Core/Lib/include/dynamic_smooth.h',
                      'sha256': '80a4f6ac0805d7151d9af25468366c7bfa89974a62e86fb68b29819b6ef4c5b1'},
 'float_expo_table.c': {'git_blob_sha1': '295873e6db459497b11403b9ac849d0760553a5e',
                        'path': 'Production Modules/ROOM/firmware/Reverb/Core/Lib/float_expo_table.c',
                        'sha256': '49151712734e1095f97e00bd001c7cdb3332a81615ebe392d16c5b5a52537f56'},
 'float_expo_table.h': {'git_blob_sha1': '4b5b7bf971a89fb121a05618dad10921fe13c3bc',
                        'path': 'Production Modules/ROOM/firmware/Reverb/Core/Lib/include/float_expo_table.h',
                        'sha256': 'cbcb5121056a99a842a82c9e4fe8e90d464485540a96ac498ac624e86b29d7dd'},
 'gpio.c': {'git_blob_sha1': 'e494c39c1f5db9ce4a08aebf94951cffb9db3ffd',
            'path': 'Production Modules/ROOM/firmware/Reverb/Core/Src/gpio.c',
            'sha256': '21885a474fe71b03b9bf0d71289f4a29146053ae4efa928f9bf7d00882c3209c'},
 'lerp.c': {'git_blob_sha1': '72d89177ce36c24e662d5382c12fed3efdb7b18c',
            'path': 'Production Modules/ROOM/firmware/Reverb/Core/Lib/lerp.c',
            'sha256': '61459f1607d59db87c44f4cce66a9b639c809507583c7db977f0871df81ab309'},
 'lerp.h': {'git_blob_sha1': '44ac50ae66beb5e9518022d2434aefa53766dee5',
            'path': 'Production Modules/ROOM/firmware/Reverb/Core/Lib/include/lerp.h',
            'sha256': '718782dea5c6b60f9aea76808a8c197738f4b238cf19946dab73f3fb6ba52be0'},
 'main.c': {'git_blob_sha1': 'fea5afd80efaaf9ea6708354c4bbb975b50980de',
            'path': 'Production Modules/ROOM/firmware/Reverb/Core/Src/main.c',
            'sha256': '35b10a807c57d132f8c75d1230d3841eaef0c71dd75966500e2d785e8d79aca0'},
 'main.h': {'git_blob_sha1': 'e48ec2f1a3051cd3cf7ff6eff4737968d665f794',
            'path': 'Production Modules/ROOM/firmware/Reverb/Core/Inc/main.h',
            'sha256': '61912c951d052db15f4a14d996e2b9ab21d97e08b4c5d19e4b4950c841b67498'},
 'makefile': {'git_blob_sha1': '108417288ece00f08e9c396664e25ad6b36f2b58',
              'path': 'Production Modules/ROOM/firmware/Reverb/Debug/makefile',
              'sha256': '8e3e44d4617b179ae453aea6f71874953659975fa1c557758cd7c75c7b7edac6'},
 'room_REV1.dch': {'git_blob_sha1': '6dc8507db303279ecf8169785ab7b03fa5de7997',
                   'path': 'Production Modules/ROOM/diptrace/room_REV1.dch',
                   'sha256': 'f4c630aca02cae2922ec873b524360afd18153e4b95eb724badb0fc86490b2cc'},
 'room_REV1.dip': {'git_blob_sha1': '2ae7c01a4d213b19d887effb8a775c3c1bb23b07',
                   'path': 'Production Modules/ROOM/diptrace/room_REV1.dip',
                   'sha256': 'aace6ff5968e625257ae90f0346562e38593a5ac7e70726c0b8af339a84a64c5'},
 'room_REV1_JLCBOM.csv': {'git_blob_sha1': '8222ed0c1dbfd3c716daf40e87ce1cf75fc4f510',
                          'path': 'Production Modules/ROOM/jlcpcb/room_REV1_JLCBOM.csv',
                          'sha256': 'ec09e59a4d36d59150aaea858c4e94af2700f8eb8cbaa5361ee4476660627c58'},
 'room_REV1_JLCXY.csv': {'git_blob_sha1': '24f5e65ade1a826f00a4fca8f3bb49811bf01e97',
                         'path': 'Production Modules/ROOM/jlcpcb/room_REV1_JLCXY.csv',
                         'sha256': 'c6eec4abdd0921da09349506a0d0a761eeba66832320872cc853516847ab967f'},
 'room_REV1_gerber.zip': {'git_blob_sha1': 'f88f9e228acbba2f0a0385694a885a62bd7b7f33',
                          'path': 'Production Modules/ROOM/jlcpcb/room_REV1_gerber.zip',
                          'sha256': '747d9ae434f6b0b32751a04423ecee6434748049f87572d465d593cdd2c3681a'},
 'sandbox.c': {'git_blob_sha1': 'bf1f6d7f8f88a716dadcbd12878ecb80a8ed7285',
               'path': 'Production Modules/ROOM/firmware/Reverb/Core/Src/sandbox.c',
               'sha256': 'd2753097b077661f72251d56f58966a1612e2e8354404a6d8e8f48f97e6fc62d'},
 'sandbox.h': {'git_blob_sha1': '236204da34eb47f5b78aa49ec1dc7613a93bf9c9',
               'path': 'Production Modules/ROOM/firmware/Reverb/Core/Inc/sandbox.h',
               'sha256': 'af4b53a452e3b20c44319c6864070ecdea7e02db25972fcaf9b0c1e43c90a308'},
 'shared_delays.c': {'git_blob_sha1': '97adac96ab5c6ad364cc574c70d59f29e8239cfd',
                     'path': 'Production Modules/ROOM/firmware/Reverb/Core/Lib/shared_delays.c',
                     'sha256': '2f4007766d820c34332c450ebf6142fa103e268339908f4f61c080c7148d69e9'},
 'shared_delays.h': {'git_blob_sha1': '12c242ca6b7d3ee35837b599e3807c430eb700ad',
                     'path': 'Production Modules/ROOM/firmware/Reverb/Core/Lib/include/shared_delays.h',
                     'sha256': '5dfc4f67e611c69cbd8dcaa9e5733bc6f843d769ef7000c0221514e6bdf4d72b'},
 'stm32g4xx_hal_conf.h': {'git_blob_sha1': 'ccf3fe3786300ce30ee5d3b9056ec7f7646ca073',
                          'path': 'Production Modules/ROOM/firmware/Reverb/Core/Inc/stm32g4xx_hal_conf.h',
                          'sha256': 'a8ef02e4ea8fc26df80f7db1b6beac008bc6b8b35f3a811d3158585238b8bb60'},
 'stm32g4xx_it.c': {'git_blob_sha1': '3d6e8ece67ba6afdce02e4b7b5d9c06c7a6dab4b',
                    'path': 'Production Modules/ROOM/firmware/Reverb/Core/Src/stm32g4xx_it.c',
                    'sha256': '2c9c65773e3bd201558dd5b6694a4125b2555f5dd53f28aef691c6812e0a11e4'},
 'tanh_lookup_table.c': {'git_blob_sha1': '72db8022d8d12448c602f6167c0d95c2dc9837a1',
                         'path': 'Production Modules/ROOM/firmware/Reverb/Core/Src/tanh_lookup_table.c',
                         'sha256': 'ade2c04e2f162211ba78c0f08a5b7a8492400a3090986136d25d27dcbadee1dc'},
 'tanh_lookup_table.h': {'git_blob_sha1': 'da26dfeb5a1c4b799a3c37161cf242ddb0ea412d',
                         'path': 'Production Modules/ROOM/firmware/Reverb/Core/Inc/tanh_lookup_table.h',
                         'sha256': '6499531fe0648989538052e40607ce22970bce5d1a76b96681c0f2aab2b62bff'},
 'tim.c': {'git_blob_sha1': '75e171081e6f45b7f4da14c15e85e45d871f0b42',
           'path': 'Production Modules/ROOM/firmware/Reverb/Core/Src/tim.c',
           'sha256': '56afdb1f38a5cec51822adcbd221cfd13eccb0b3e1f7dc77806b31e4042413a5'}}
def pinned(directory):
    out={}
    for name,a in ASSETS.items():
        p=Path(directory)/name
        if p.is_symlink()or not p.is_file():raise ValueError("Missing pinned original: "+name)
        b=p.read_bytes()
        if sha256(b).hexdigest()!=a["sha256"]or sha1(f"blob {len(b)}\0".encode()+b).hexdigest()!=a["git_blob_sha1"]:
            raise ValueError("Original ROOM source differs: "+name)
        out[name]=b
    if not all(b"[CC0]"in out[n]for n in ("ROOT-README.md","PRODUCTION-README.md")):
        raise ValueError("Original author license differs")
    return out

def measure(directory):
    f=pinned(directory);schem=f["room_REV1.dch"]
    if not schem.startswith(b"\x07DTSCH")or not f["room_REV1.dip"].startswith(b"\x07DTBOARD"):
        raise ValueError("Native DipTrace file identity differs")
    if b"STM32G431KBU3,U6"not in f["room_REV1_JLCBOM.csv"]or b"Mcu.UserName=STM32G431KBUx"not in f["Reverb.ioc"]:
        raise ValueError("Original BOM/firmware target differs")
    with HTTPServer(("127.0.0.1",0),Quiet)as s:
        t=Thread(target=s.serve_forever,daemon=True);t.start()
        try:native={r:call(s.server_address,r,schem,"application/octet-stream")for r in ("/circuit-graph","/convert")}
        finally:s.shutdown();t.join()
    if any(v["http"]!=415 for v in native.values()):raise ValueError("Expected unsupported native file refusal")
    return {"scope":"original_Super_Synthesis_ROOM_Rev1_hardware_and_selected_firmware_intake",
            "source_revision":REVISION,"source_assets":ASSETS,"author_design_license":"CC0","native":native,
            "hardware_BOM_target":"STM32G431KBU3","firmware_project_config_target":"STM32G431KBUx",
            "firmware_ELF_header":elf_header(f["ROOM_2024.elf"]),
            "firmware_executed_or_flashed":False,"firmware_complete_source_archive_qualified":False,
            "source_to_binary_reproducibility_qualified":False,"native_pin_net_export_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
