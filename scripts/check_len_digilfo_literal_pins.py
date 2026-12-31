"""Literal legacy pin geometry, exact external DAC library aliases, no annotation."""
import argparse,json,re,sys
from collections import Counter
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_digilfo_intake import pinned,inventory
from scripts.check_len_noise_sh_literal_pins import definitions,coordinate
DAC_SHA="7538546b88d14b678068219cb67b792acd1df04197273b2fa3efa978836c0cbb"
DAC_TAG="5.1.10"
DAC_COMMIT="6dec5004b6a2679c19d4857bda2f90c5ab3a5726"
DAC_URL="https://gitlab.com/kicad/libraries/kicad-symbols/-/raw/5.1.10/Analog_DAC.lib"

def aliases(raw):
    a={}
    for m in re.finditer(r'^DEF (\S+) [^\r\n]*\r?\n(.*?)^ENDDEF',raw.decode(),re.M|re.S):
        for line in m[2].splitlines():
            if line.startswith("ALIAS "):
                for name in line.split()[1:]:
                    if name in a:raise ValueError("Ambiguous external legacy symbol alias")
                    a[name]=m[1]
    return a

def pin_rows(files,dac):
    local=definitions(files["LFO-DigiVC.lib"]);external=definitions(dac);a=aliases(dac)
    if {k:a.get(k)for k in ("MCP4821","MCP4822")}!={"MCP4821":"MCP4801","MCP4822":"MCP4802"}:raise ValueError("Official version-matched DAC aliases differ")
    rows=[];pinless=[];matrices=Counter()
    for sheet in ("LFO-DigiVC.sch","Main.sch"):
        for m in re.finditer(r'^\$Comp\s*\n(.*?)^\$EndComp',files[sheet].decode(),re.M|re.S):
            block=m[1];symbol,ref=re.search(r'^L (\S+) (\S+)',block,re.M).groups()
            unit,conv,stamp=re.search(r'^U (\d+) (\d+) (\S+)',block,re.M).groups();unit,conv=int(unit),int(conv)
            pos=tuple(map(int,re.search(r'^P (\d+) (\d+)',block,re.M).groups()))
            mat=tuple(map(int,block.strip().splitlines()[-1].split()));namespace,name=symbol.split(":",1)
            if namespace=="LFO-DigiVC":lib=local;resolved=name
            elif namespace=="Analog_DAC"and name in ("MCP4821","MCP4822"):lib=external;resolved=a[name]
            else:raise ValueError("Unbound legacy library")
            if resolved not in lib:raise ValueError("Missing exact symbol definition")
            sel=[v for v in lib[resolved]if int(v[9])in(0,unit)and int(v[10])in(0,conv)]
            matrices[mat]+=1
            if not sel:pinless.append({"sheet":sheet,"reference":ref,"symbol":symbol,"stamp":stamp})
            for v in sel:
                at=coordinate(pos,mat,tuple(map(int,v[3:5])))
                rows.append({"sheet":sheet,"reference":ref,"symbol":symbol,"unit":unit,"stamp":stamp,"pin":v[2],
                   "pin_name":v[1],"electrical_type":v[11],"at":list(at),"official_external_alias":resolved if namespace=="Analog_DAC"else None})
    nonpower=[v for v in rows if not v["reference"].startswith("#")]
    # Unannotated C? declarations retain separate original stamp identities.
    dup=Counter((v["reference"] if v["reference"]!="C?"else v["stamp"],v["pin"])for v in nonpower)
    repeated=[{"reference_or_unannotated_stamp":r,"pin":p,"instances":n}for (r,p),n in sorted(dup.items())if n>1]
    stamps={v["stamp"]for v in nonpower if v["reference"]=="C?"}
    if len(rows)!=279 or len(nonpower)!=232 or repeated or stamps!={"610DAFA9","610DB012"}or len(pinless)!=1 or pinless[0]["reference"]!="H1":
        raise ValueError("Exact original literal pin geometry population differs")
    if sum(v["official_external_alias"] is not None for v in rows)!=16:raise ValueError("Exact external DAC pin population differs")
    return {"pin_declarations":len(rows),"nonpower_pin_declarations":len(nonpower),"power_pin_declarations":len(rows)-len(nonpower),
            "repeated_identity_pins":repeated,"pinless_declarations":pinless,
            "orientation_matrix_counts":[{"matrix":list(k),"count":n}for k,n in sorted(matrices.items())],
            "coincident_pin_coordinate_groups":sum(x>1 for x in Counter((v["sheet"],*v["at"])for v in rows).values()),
            "unannotated_pin_stamp_identities":sorted({v["stamp"]for v in nonpower if v["reference"]=="C?"}),
            "pins":rows}

def measure(directory):
    files=pinned(directory);inventory(files);dac=(directory/"analog-dac-5.1.10.lib").read_bytes();tag=json.loads((directory/"official-kicad-symbol-tag.json").read_text())
    if sha256(dac).hexdigest()!=DAC_SHA or tag["name"]!=DAC_TAG or tag["commit"]["id"]!=DAC_COMMIT:raise ValueError("Exact official DAC library baseline differs")
    return {"scope":"legacy_literal_digital_LFO_geometry_with_official_version_matched_DAC_aliases",
            "official_DAC_symbol_tag":DAC_TAG,"official_DAC_symbol_commit":DAC_COMMIT,"official_DAC_symbol_URL":DAC_URL,
            "official_DAC_symbol_sha256":DAC_SHA,"author_exact_DAC_library_verified":False,"original_source_changed":False,
            "literal_pin_geometry":pin_rows(files,dac),"net_connectivity_certified":False,"firmware_compilation_or_execution_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory),sort_keys=True,separators=(",",":"),allow_nan=False))
