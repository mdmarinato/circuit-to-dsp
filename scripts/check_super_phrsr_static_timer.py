"""Static compiled PHRSR timing bound from exact original listing and load bytes."""
import argparse,json,re,sys
from fractions import Fraction
from hashlib import sha1,sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_super_phrsr_intake import pinned
from scripts.check_super_phrsr_firmware_identity import exact,payload,config_review
from scripts.check_super_svfs_v2164 import page

LIST="firmware/PHRSR_V4/Debug/PHRSR_V4.list"
LIST_SHA="be6071824107d25f510b00329ac9dbf7355e4cae3271ec4cba748ad9751acc95"
LIST_GIT="4ca8591922c430b1c28edb000f32958325184541"
DOCS={"ST_STM32F334_DATASHEET.pdf":"4727fd8b6c87c9e0780998ac347f98900e6f1573e534780b405584b38acafbf9",
      "ST_RM0364.pdf":"c4b6095b6dd3979837a2eccce322e9c4b070241b946584e1b0e0a64008a4985f"}
FLASH=0x08000000
RANGES=((0x8000c6c,0x8000c82),(0x8001382,0x80013ca),(0x8001412,0x8001412),
        (0x800190c,0x8001920),(0x8001954,0x8001956))

def checked_rows(listing,raw):
    rows={}
    for line in listing.decode("utf-8").splitlines():
        m=re.match(r"^\s*([0-9a-f]+):\s+([0-9a-f]{4}(?:\s+[0-9a-f]{4})?)\s+([a-z.]+)\b(.*)$",line)
        if not m:continue
        address=int(m[1],16)
        if not any(a<=address<=b for a,b in RANGES):continue
        if address in rows:raise ValueError("Duplicate selected instruction")
        op=b"".join(int(h,16).to_bytes(2,"little")for h in m[2].split())
        off=address-FLASH
        if off<0 or off+len(op)>len(raw)or raw[off:off+len(op)]!=op:
            raise ValueError("Selected listing instruction mismatches archived BIN")
        rows[address]={"address":hex(address),"byte_count":len(op),"sha256":sha256(op).hexdigest(),
                       "mnemonic":m[3],"operands":m[4].strip()}
    for address,mnemonic,operand in [(0x8000c6c,"movs","#0"),(0x8000c6e,"movw","#45000"),
                                    (0x8000c78,"mov.w","#512"),(0x8000c82,"bl","TIM_TimeBaseInit"),
                                    (0x800138e,"orr.w","#1024"),(0x800139e,"orr.w","#3670016"),
                                    (0x80013bc,"orr.w","#2"),(0x8001412,"bl","SystemInit"),
                                    (0x800191c,"str","#44"),(0x8001920,"strh","#40"),
                                    (0x8001956,"str","#20")]:
        row=rows.get(address,{})
        if row.get("mnemonic")!=mnemonic or operand not in row.get("operands",""):
            raise ValueError("Expected timing instruction not witnessed")
    if len(rows)!=51:raise ValueError("Selected original instruction population differs: "+str(len(rows)))
    return [{k:v for k,v in row.items()if k!="operands"}for row in rows.values()]

def nominal_clock(hsi=8000000,*,arr=45000,psc=0,apb_divider=2,incorrect_ckd_counter=False,incorrect_arr=False):
    hclk=Fraction(hsi,2)*16
    pclk=hclk/apb_divider
    tim=pclk*(1 if apb_divider==1 else 2)
    if incorrect_ckd_counter:tim/=4
    ticks=(psc+1)*(arr+(0 if incorrect_arr else 1))
    rate=tim/ticks
    return {"nominal_HCLK_Hz":int(hclk),"nominal_PCLK1_Hz":int(pclk),"nominal_TIM3_input_Hz":int(tim),
            "nominal_update_rate_fraction_Hz":[rate.numerator,rate.denominator],"nominal_update_rate_Hz":float(rate),
            "nominal_steady_period_us":float(Fraction(1000000,1)/rate)}

def measure(directory):
    f=pinned(directory);g=exact(directory);b=f["firmware/PHRSR_2024.elf"]
    _,_,raw=payload(b);binfile=g["firmware/PHRSR_V4/Debug/PHRSR_V4.bin"]
    if raw!=binfile:raise ValueError("Earlier archived load image correspondence differs")
    listing=(directory/LIST).read_bytes()
    if sha256(listing).hexdigest()!=LIST_SHA or sha1(f"blob {len(listing)}\0".encode()+listing).hexdigest()!=LIST_GIT:
        raise ValueError("Exact original disassembly listing differs")
    for name,want in DOCS.items():
        p=directory/name
        if p.is_symlink()or not p.is_file()or sha256(p.read_bytes()).hexdigest()!=want:raise ValueError("Primary clock document differs")
    clock=page(directory/"ST_STM32F334_DATASHEET.pdf",19,19)
    up=page(directory/"ST_RM0364.pdf",482,482);ckd=page(directory/"ST_RM0364.pdf",524,524)
    if not all(v in clock for v in ("8 MHz","If (APB1 prescaler","=1) x1 else x2","TIM 2, 3, 6, 7"))or not all(v in up for v in ("Upcounting mode","counts from 0 to the auto-reload value"))or not all(v in ckd for v in ("Clock division","sampling clock used by the digital filters","4 × tCK_INT")):
        raise ValueError("Clock tree reference and counter semantics differ")
    rows=checked_rows(listing,raw)
    bad=bytearray(raw);bad[0x8000c6c-FLASH]^=1
    try:checked_rows(listing,bytes(bad))
    except ValueError:detected=True
    else:raise ValueError("Instruction tamper escaped")
    return {"scope":"PHRSR_static_nominal_TIM3_steady_overflow_from_original_load_bytes",
            "author_listing_sha256":LIST_SHA,"author_listing_git_blob_sha1":LIST_GIT,"clock_document_sha256":DOCS,
            "load_image_sha256":sha256(raw).hexdigest(),"selected_instruction_rows":rows,
            "matched_instruction_rows":len(rows),"instruction_tamper_refused":detected,
            "nominal_clock":nominal_clock(),"wrong_CKD_counter_divide_rate_Hz":nominal_clock(incorrect_ckd_counter=True)["nominal_update_rate_Hz"],
            "wrong_exclusive_ARR_rate_Hz":nominal_clock(incorrect_arr=True)["nominal_update_rate_Hz"],
            "compiled_register_writes_include_EGR_update":True,"actual_initial_interrupt_and_steady_hardware_ISR_cadence_qualified":False,
            "firmware_ELF_executed_or_flashed":False,"source_to_binary_reproducibility_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
