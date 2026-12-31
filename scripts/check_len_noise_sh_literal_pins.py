"""Literal legacy pin geometry reconstruction from exact source and official 5.1.10 library.

The author installation is not available. Pin declarations are not inferred
net connectivity; repeated unit pins remain separate.
"""
import argparse,json,re,sys
from collections import Counter
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_noise_sh_intake import pinned,inventory

POWER_SHA="45f1d0bb79a64566db52e189f9109c430fb364b4b4882397bcc9f9ebadf5516f"
POWER_TAG="5.1.10"
POWER_COMMIT="6dec5004b6a2679c19d4857bda2f90c5ab3a5726"
POWER_URL="https://gitlab.com/kicad/libraries/kicad-symbols/-/raw/5.1.10/power.lib"


def definitions(raw):
    out={}
    for m in re.finditer(r'^DEF (\S+) [^\r\n]*\r?\n(.*?)^ENDDEF',raw.decode(),re.M|re.S):
        if m[1] in out:raise ValueError("Duplicate exact legacy library definition")
        out[m[1]]=[v.split()for v in m[2].splitlines()if v.startswith("X ")]
    return out


def coordinate(pos,mat,pin):
    if len(mat)!=4:raise ValueError("Invalid legacy symbol orientation")
    a,b,c,d=mat
    if any(x not in (-1,0,1)for x in mat) or abs(a*d-b*c)!=1 or a*a+b*b!=1 or c*c+d*d!=1 or a*c+b*d:
        raise ValueError("Nonorthogonal legacy orientation")
    x,y=pos;px,py=pin
    return x+a*px+b*py,y+c*px+d*py


def pin_rows(files,power):
    local=definitions(files["Noise-SH.lib"])
    external=definitions(power);rows=[];pinless=[];matrices=Counter()
    for sheet in ("PanelMisc.sch","Main.sch"):
        s=files[sheet].decode()
        for m in re.finditer(r'^\$Comp\s*\n(.*?)^\$EndComp',s,re.M|re.S):
            block=m[1];symbol,ref=re.search(r'^L (\S+) (\S+)',block,re.M).groups()
            unit,conv,stamp=re.search(r'^U (\d+) (\d+) (\S+)',block,re.M).groups()
            unit,conv=int(unit),int(conv)
            pos=tuple(map(int,re.search(r'^P (\d+) (\d+)',block,re.M).groups()))
            mat=tuple(map(int,block.strip().splitlines()[-1].split()))
            namespace,name=symbol.split(":",1)
            if namespace=="Noise-SH":lib=local
            elif namespace=="power" and name in ("+12VA","-12VA"):lib=external
            else:raise ValueError("Unbound legacy symbol library")
            if name not in lib:raise ValueError("Missing exact symbol definition")
            sel=[v for v in lib[name]if int(v[9])in(0,unit) and int(v[10])in(0,conv)]
            matrices[mat]+=1
            if not sel:pinless.append({"sheet":sheet,"reference":ref,"symbol":symbol})
            for v in sel:
                at=coordinate(pos,mat,tuple(map(int,v[3:5])))
                rows.append({"sheet":sheet,"reference":ref,"symbol":symbol,"unit":unit,"pin":v[2],
                             "pin_name":v[1],"electrical_type":v[11],"at":list(at),"external_official":namespace=="power"})
    nonpower=[v for v in rows if not v["reference"].startswith("#")]
    dup=Counter((v["reference"],v["pin"])for v in nonpower)
    repeated=[{"reference":r,"pin":p,"instances":n}for (r,p),n in sorted(dup.items())if n>1]
    if len(rows)!=281 or len(nonpower)!=236 or pinless!=[{"sheet":"PanelMisc.sch","reference":"H1","symbol":"Noise-SH:PCB_Delptronics_MCS_4HP--lmp-synth"}]:
        raise ValueError("Exact literal pin population differs.")
    if repeated!=[{"reference":"U3","pin":"14","instances":2},{"reference":"U3","pin":"7","instances":2}]:
        raise ValueError("Original multiple unit power pin declarations differ.")
    return {"pin_declarations":len(rows),"nonpower_pin_declarations":len(nonpower),"power_pin_declarations":len(rows)-len(nonpower),
            "repeated_nonpower_pin_identities":repeated,"pinless_declarations":pinless,
            "orientation_matrix_counts":[{"matrix":list(k),"count":n}for k,n in sorted(matrices.items())],
            "coincident_pin_coordinate_groups":sum(x>1 for x in Counter((v["sheet"],*v["at"])for v in rows).values()),
            "pins":rows}


def measure(directory):
    files=pinned(directory);inventory(files)
    power=(directory/"power-legacy-candidate.lib").read_bytes()
    tag=json.loads((directory/"power-legacy-tag.json").read_text())
    if sha256(power).hexdigest()!=POWER_SHA or tag["name"]!=POWER_TAG or tag["commit"]["id"]!=POWER_COMMIT:
        raise ValueError("Exact official historical power symbol baseline differs.")
    return {"scope":"legacy_literal_symbol_pin_geometry_with_official_version_reconstruction",
            "official_power_symbol_tag":POWER_TAG,"official_power_symbol_commit":POWER_COMMIT,
            "official_power_symbol_URL":POWER_URL,"official_power_symbol_sha256":POWER_SHA,
            "author_exact_power_library_verified":False,"original_source_changed":False,
            "literal_pin_geometry":pin_rows(files,power),"net_connectivity_certified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory),sort_keys=True,separators=(",",":"),allow_nan=False))
