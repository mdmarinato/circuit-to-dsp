"""Static PHRSR archived ELF payload and source config identity; no execution or rebuilding."""
import argparse,json,re,struct,sys
from hashlib import sha1,sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_super_phrsr_intake import pinned,elf_header
from scripts.check_super_phrsr_visual_firmware import uncomment
EXTRA={
    "firmware/PHRSR_V4/Core/Inc/stm32F334_config.h": {
        "sha256": "7027f7a5b9f437ff89db8e6d1253c90ba0d0cda82d9cbd52b00be66ef9fa313a",
        "git": "ef87b6f293aba0ff2029ca376553f291fc350280"
    },
    "firmware/PHRSR_V4/Core/Inc/expo_lut.h": {
        "sha256": "f7215a22cddebdc9423753d92755c17f600ed8818a9482342ad0f62c5d40098d",
        "git": "247be3269f02e5bb935076dbade6c1d2b4eb3c56"
    },
    "firmware/PHRSR_V4/Core/Src/system_stm32f30x.c": {
        "sha256": "9f3ceb5a8ca1dd393402d383dbb21fd238778eeea0e37fe86509d12caabee475",
        "git": "aaf2b2b2aeb2ef217fd58c385a671afbd6129aab"
    },
    "firmware/PHRSR_V4/Core/Startup/startup_stm32.s": {
        "sha256": "a30e18493c41247587647df259f07c7376cb9dafd6328561996760787fe2416b",
        "git": "e6acf8ae4bcca754c1430e33517fbe9e732028bb"
    },
    "firmware/PHRSR_V4/STM32F334K4TX_FLASH.ld": {
        "sha256": "00fa08481b091b3d24af17f7433799e2a3218305e6bf328ea3660707903971d1",
        "git": "dfd1047d49a5f15fdc0c4edea9b7e068196ad087"
    },
    "firmware/PHRSR_V4/Debug/PHRSR_V4.elf": {
        "sha256": "791edc911dd05f689f91fe9dfa8ae9862963255dc9c05fd996c002a1fe25eb29",
        "git": "dd7cda15bddb9179a0f3368a0be5d5220f95765b"
    },
    "firmware/PHRSR_V4/Debug/PHRSR_V4.bin": {
        "sha256": "71b1de1300e74fddfacd88e541c735a965a56d83c251ea74e142b3a3fb37ac52",
        "git": "8f7d385591849564640df35224e78be71fd62710"
    },
    "firmware/PHRSR_V4/Debug/PHRSR_V4.map": {
        "sha256": "be18d20afb59b4305cbec39bf414dd2a0e4075975806afdfa8130dc4c81deb50",
        "git": "41f192fbf72a15b19ccb22b4d2a014a96e3e172d"
    },
    "firmware/PHRSR_V4/Debug/makefile": {
        "sha256": "29a55b3a29f070a66f1d704e54a984c0b918d6286a116b547f6e6a440db9c35c",
        "git": "93f00c83df91da640ac70145d462702cef1416b0"
    }
}

def exact(directory):
    out={}
    for name,ids in EXTRA.items():
        p=Path(directory)/name
        if p.is_symlink()or not p.is_file():raise ValueError("Missing exact firmware asset")
        b=p.read_bytes()
        if sha256(b).hexdigest()!=ids["sha256"] or sha1(f"blob {len(b)}\0".encode()+b).hexdigest()!=ids["git"]:
            raise ValueError("Exact firmware asset differs: "+name)
        out[name]=b
    return out

def payload(data):
    elf_header(data)
    entry,offset=struct.unpack_from("<II",data,24)
    width,num=struct.unpack_from("<HH",data,42)
    if width!=32 or num!=3 or offset<52 or offset+width*num>len(data):
        raise ValueError("Unsupported or truncated ELF program headers")
    segments=[];image=bytearray();next_address=0x08000000
    for i in range(num):
        typ,start,virt,phys,filesize,memsize,flags,align=struct.unpack_from("<8I",data,offset+i*width)
        if typ!=1 or start+filesize>len(data) or filesize>memsize or phys!=next_address:
            raise ValueError("Noncontiguous or invalid original load segment")
        if phys+filesize>0x08004000:raise ValueError("Payload exceeds archived 16K linker flash interval")
        segments.append({"file_offset":start,"virtual_address":virt,"physical_address":phys,"file_bytes":filesize,
                         "memory_bytes":memsize,"flags":flags,"alignment":align})
        image.extend(data[start:start+filesize]);next_address+=filesize
    if not 0x08000000<=entry<next_address:raise ValueError("Entry outside load image")
    return entry,segments,bytes(image)

def config_review(header,system,linker,ioc):
    c=uncomment(header.decode());s=uncomment(system.decode());l=uncomment(linker.decode());i=ioc.decode()
    for pattern in (r"ADC_RegularChannelConfig\(ADC1,\s*ADC_Channel_11,\s*1,\s*ADC_SampleTime_601Cycles5",
                    r"ADC_RegularChannelConfig\(ADC1,\s*ADC_Channel_12,\s*2,\s*ADC_SampleTime_601Cycles5",
                    r"DMA_BufferSize\s*=\s*2",r"DMA_MemoryBaseAddr\s*=\s*\(uint32_t\)\s*&ADC\[0\]",
                    r"DMA_Mode\s*=\s*DMA_Mode_Circular",r"DMA_MemoryInc\s*=\s*DMA_MemoryInc_Enable",
                    r"ADC_Resolution\s*=\s*ADC_Resolution_12b",r"TIM_Period\s*=\s*45000",
                    r"TIM_Prescaler\s*=\s*0",r"TIM_ClockDivision\s*=\s*TIM_CKD_DIV4"):
        if not re.search(pattern,c):raise ValueError("Original static ADC/timer config differs")
    for pattern in (r"#define PLL_SOURCE_HSI",r"SystemCoreClock\s*=\s*72000000",r"RCC_CFGR_PLLSRC_HSI_Div2.*RCC_CFGR_PLLMULL16",
                    r"RCC_CFGR_PPRE1_DIV2"):
        if not re.search(pattern,s):raise ValueError("Original static clock config differs")
    if "RCC.SYSCLKFreq_VALUE=8000000" not in i or not re.search(r"FLASH\s*\(rx\)\s*:\s*ORIGIN\s*=\s*0x8000000,\s*LENGTH\s*=\s*16K",l):
        raise ValueError("Original IOC or linker clock/flash config differs")
    return {"ADC_regular_ranks":[[1,11,"PB0_DC"],[2,12,"PB1_RATE"]],"ADC_DMA_buffer_indices":[0,1],
            "ADC_resolution_bits":12,"ADC_sample_cycles":601.5,
            "TIM3_source_register_period":45000,"TIM3_source_prescaler":0,"TIM3_source_CKD":"DIV4",
            "IOC_declared_SYSCLK_Hz":8000000,"SystemCoreClock_initial_variable_Hz":72000000,
            "source_selected_PLL":"HSI/2 x16","source_APB1_divider":2,
            "linker_flash_origin":0x08000000,"linker_flash_bytes":16384,
            "actual_clock_frequency_and_timer_period_qualified":False}

def measure(directory):
    f=pinned(directory);g=exact(directory);base="firmware/PHRSR_V4/"
    a=f["firmware/PHRSR_2024.elf"];b=g[base+"Debug/PHRSR_V4.elf"];raw=g[base+"Debug/PHRSR_V4.bin"]
    ea,sa,pa=payload(a);eb,sb,pb=payload(b)
    if not(ea==eb and sa==sb and pa==pb==raw) or a==b:raise ValueError("Archival payload comparison changed")
    tampered=bytearray(a);tampered[sa[0]["file_offset"]]^=1
    if payload(bytes(tampered))[2]==raw:raise ValueError("Changed executable payload escaped")
    try:payload(a[:52])
    except ValueError:truncated=True
    else:raise ValueError("Truncated program table escaped")
    conf=config_review(g[base+"Core/Inc/stm32F334_config.h"],g[base+"Core/Src/system_stm32f30x.c"],
                       g[base+"STM32F334K4TX_FLASH.ld"],f[base+"PHRSR_V4.ioc"])
    return {"scope":"PHRSR_static_archived_ELF_load_image_identity_and_source_configuration",
            "additional_exact_firmware_assets":EXTRA,"ELF_file_byte_count":len(a),
            "ELF_whole_file_different_byte_positions":sum(x!=y for x,y in zip(a,b)),
            "entry_point":ea,"matching_program_headers":sa,
            "load_image_bytes":len(pa),"load_image_sha256":sha256(pa).hexdigest(),
            "ELFs_and_original_BIN_load_image_byte_identical":True,
            "negative_payload_byte_control_detected":True,"truncated_ELF_refused":truncated,
            "source_configuration":conf,"firmware_executed_or_flashed":False,
            "source_to_binary_reproducibility_qualified":False,"firmware_complete_source_archive_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
