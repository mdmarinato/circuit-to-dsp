"""Exact original BOM/placement correspondence and bounded Gerber archive review."""
import argparse,csv,io,json,math,re,sys,zipfile
from collections import Counter
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_super_scanner_intake import pinned,HASHES

def compare(bom,xy,archive,outline_name="BoardOutline.gbr"):
    b=list(csv.DictReader(io.StringIO(bom.decode("utf-8-sig"))));p=list(csv.DictReader(io.StringIO(xy.decode("utf-8-sig"))))
    bm={};pl={}
    for row in b:
        for ref in row["Designator"].split(","):
            ref=ref.strip()
            if not ref or ref in bm:raise ValueError("Duplicate or empty BOM designator")
            bm[ref]=row["Comment"]
    for row in p:
        ref=row["Designator"]
        if not ref or ref in pl:raise ValueError("Duplicate or empty placement designator")
        a,bv,r=(float(row[k])for k in ("Mid X","Mid Y","Rotation"))
        if not all(math.isfinite(x)for x in (a,bv,r))or row["Layer"]not in ("Top","Bottom"):raise ValueError("Invalid placement field")
        pl[ref]=(a,bv,row["Layer"],r)
    if bm.keys()!=pl.keys():raise ValueError("BOM/placement designator mismatch")
    with zipfile.ZipFile(io.BytesIO(archive))as z:
        names=z.namelist()
        if len(names)!=len(set(names))or any(Path(n).name!=n for n in names) or z.testzip()is not None:raise ValueError("Unsafe or corrupt archive")
        raw=z.read(outline_name).decode("ascii")
        if "%MOIN*%"not in raw or "%FSLAX26Y26*%"not in raw:raise ValueError("Unreviewed coordinate units")
        # Exact source has one rectangular path, modal coordinate omission.
        m=re.findall(r"^(X\d+)?(Y\d+)?D([12])\*\r?$",raw,re.M);points=[];x=y=None
        for sx,sy,_ in m:
            if sx:x=int(sx[1:])*25.4/1e6
            if sy:y=int(sy[1:])*25.4/1e6
            if x is None or y is None:raise ValueError("Unbound outline vertex")
            points.append((x,y))
        if len(points)!=5 or points[0]!=points[-1] or len(set(points))!=4:raise ValueError("Outline not one closed rectangle")
        lo=(min(x for x,y in points),min(y for x,y in points));hi=(max(x for x,y in points),max(y for x,y in points))
        if set(points)!=set((x,y)for x in (lo[0],hi[0])for y in (lo[1],hi[1])):raise ValueError("Nonrectangular outline")
        outside=[k for k,(x,y,_,_)in pl.items()if not(lo[0]<=x<=hi[0]and lo[1]<=y<=hi[1])]
        drill=z.read("Through.drl").decode("ascii");tools=re.findall(r"^T(\d+)C([\d.]+)\r?$",drill,re.M)
        entries=[{"name":i.filename,"bytes":i.file_size,"sha256":sha256(z.read(i)).hexdigest()}for i in z.infolist()]
    groups=Counter(ref.rsplit("_",1)[-1]if "_"in ref else "root" for ref in bm)
    return {"bom_designators":len(bm),"placement_designators":len(pl),"common":len(bm.keys()&pl.keys()),"groups":dict(groups),
            "placement_by_side":dict(Counter(v[2]for v in pl.values())),"outside_outline":outside,"outline_mm":[lo,hi],
            "main_archive_entries":entries,"drill_tool_diameters_inch":{k:float(v)for k,v in tools},
            "native_pin_or_copper_correspondence_qualified":False}

def measure(directory):
    f=pinned(directory);keys=("jlcpcb/scanner_REV2_JLCBOM.csv","jlcpcb/scanner_REV2_JLCXY.csv","jlcpcb/scanner_REV2_gerber.zip")
    r=compare(*(f[k]for k in keys));negative=[]
    for name,items in (("renamed_placement",(f[keys[0]],f[keys[1]].replace(b"C1,",b"X1,",1),f[keys[2]])),("duplicated_placement",(f[keys[0]],f[keys[1]].rstrip(b"\r\n")+b"\r\n"+f[keys[1]].splitlines()[1]+b"\r\n",f[keys[2]]))):
        try:compare(*items)
        except ValueError as e:negative.append({"control":name,"reason":str(e)})
        else:raise ValueError("Manufacturing control escaped: "+name)
    return {"scope":"original_SCANNER_revision_2_manufacturing_reference_and_geometric_bounds","source_sha256":{k:HASHES[k]for k in keys},
            **r,"negative_controls":negative,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
