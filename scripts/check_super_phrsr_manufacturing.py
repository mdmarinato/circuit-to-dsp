"""Pinned PHRSR manufacturing identities and separate panel archive outlines."""
import argparse,io,json,re,sys,zipfile
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_super_phrsr_intake import pinned,HASHES
from scripts.check_super_scanner_manufacturing import compare
from scripts.check_super_vcas_visual_boundary import bom_rows

KEYS=("jlcpcb/PHRSR_2021_V7_JLCBOM.csv","jlcpcb/PHRSR_2021_V7_JLCXY.csv","jlcpcb/PHRSR_2021_V7_gerber.zip")
PANELS={"jlcpcb/PHRSR_2022_PANEL_gerber.zip":"PHRSR_2022_PANEL",
        "jlcpcb/PHRSR_2023_PANEL_NOBORDER_gerber.zip":"PHRSR_2023_NB_PANEL"}

def panel(data,prefix):
    with zipfile.ZipFile(io.BytesIO(data))as z:
        names=z.namelist()
        if len(names)!=len(set(names))or any(Path(n).name!=n for n in names) or z.testzip()is not None:
            raise ValueError("Unsafe or corrupt panel archive")
        raw=z.read(prefix+".GKO").decode("ascii")
        if "%MOIN*%"not in raw or "%FSLAX26Y26*%"not in raw or "G04 BoardOutline*"not in raw:
            raise ValueError("Unreviewed panel format")
        tail=raw.split("G04 BoardOutline*",1)[1]
        m=re.findall(r"^(X\d+)?(Y\d+)?D([12])\*\r?$",tail,re.M)[:5]
        x=y=None;points=[]
        for sx,sy,_ in m:
            if sx:x=int(sx[1:])*25.4/1e6
            if sy:y=int(sy[1:])*25.4/1e6
            if x is None or y is None:raise ValueError("Unbound outer outline vertex")
            points.append((x,y))
        if len(points)!=5 or points[0]!=points[-1]or len(set(points))!=4:
            raise ValueError("Panel first path not a closed rectangle")
        lo=[min(x for x,y in points),min(y for x,y in points)]
        hi=[max(x for x,y in points),max(y for x,y in points)]
        if set(points)!=set((x,y)for x in (lo[0],hi[0])for y in (lo[1],hi[1])):
            raise ValueError("Panel outer rectangle differs")
        entries={n:{"sha256":sha256(z.read(n)).hexdigest(),"bytes":len(z.read(n))}for n in names}
        return {"outer_rectangle_mm":[lo,hi],"entries":entries}

def measure(directory):
    f=pinned(directory);b,xy,gerb=(f[k]for k in KEYS)
    r=compare(b,xy,gerb,outline_name="PHRSR_2021_V7.GKO")
    if bom_rows(b).get("C8")!="*RST* DNP":raise ValueError("Original C8 population marker differs")
    panels={k:panel(f[k],prefix)for k,prefix in PANELS.items()}
    a,c=panels.values()
    controls=[]
    for name,modified in (("renamed",xy.replace(b"C1,",b"X1,",1)),("duplicate",xy.rstrip(b"\r\n")+b"\r\n"+xy.splitlines()[1]+b"\r\n")):
        try:compare(b,modified,gerb,outline_name="PHRSR_2021_V7.GKO")
        except ValueError as e:controls.append({"control":name,"reason":str(e)})
        else:raise ValueError("Designator control escaped")
    return {"scope":"original_PHRSR_revision_7_main_and_distinct_panel_manufacturing_audit",
            "source_sha256":{k:HASHES[k]for k in (*KEYS,*PANELS)},**r,
            "C8_BOM_population":"DNP","C8_placement_identity_present":any(line.startswith(b"C8,")for line in xy.splitlines()),
            "panels":panels,"panel_outer_rectangles_match":a["outer_rectangle_mm"]==c["outer_rectangle_mm"],
            "panel_same_manufacturing_revision_qualified":False,"negative_controls":controls,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
