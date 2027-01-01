"""Verify exact archived read-only source catalog and regeneration offline."""
import argparse,json,subprocess,tarfile,zipfile
from hashlib import sha256
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
ROOT=Path(__file__).resolve().parents[1]
BASE_REQUIRED=("web/source-catalog.html","web/source-catalog-filter.js","web/circuit-studio.html",
          "scripts/build_source_catalog_page.py","scripts/check_schematic_test_cases.py","database/schematic-test-cases.json","database/schematic-sources.json")
SCOPED_398_REQUIRED=BASE_REQUIRED+("web/scoped-adder.html","web/scoped-attenuverter.html","web/scoped-bus-driver.html")
LOADED_BLEND_664_REQUIRED=SCOPED_398_REQUIRED+("web/ideal-loaded-blend.html","web/ideal-loaded-blend.js",
        "web/ideal-loaded-blend-kernel.js","web/ideal-loaded-blend-runtime.js","web/ideal-loaded-blend-csv.js",
        "web/scoped-signal-csv.js","circuit2dsp/loaded_blend_profile.py","scripts/build_ideal_loaded_blend_kernel.py","web/ideal-loaded-blend-source.zip","scripts/build_ideal_loaded_blend_source.py","scripts/run_ideal_loaded_blend.py","scripts/check_loaded_blend_profile_runtime.py")
REQUIRED=LOADED_BLEND_664_REQUIRED+("web/ideal-balanced-coupling.html","web/ideal-balanced-coupling.js",
        "web/ideal-balanced-coupling-kernels.js","web/ideal-balanced-coupling-runtime.js",
        "web/ideal-balanced-coupling-csv.js","scripts/build_ideal_balanced_coupling_kernels.py",
        "scripts/check_ideal_balanced_coupling_runtime.py","scripts/check_ideal_balanced_coupling_browser.cjs",
        "web/ideal-balanced-coupling-source.zip","scripts/build_ideal_balanced_coupling_source.py",
        "scripts/run_ideal_balanced_coupling.py")
def digest(x):return sha256(x).hexdigest()
def check(package,version,root:Path=ROOT):
    name=f"circuit2dsp-{version}"
    expected={n:(root/n).read_bytes() for n in REQUIRED}
    rows=[]
    for fmt,path in (("zip",package/(name+".zip")),("tar",package/(name+".tar.gz"))):
        if fmt=="zip":
            with zipfile.ZipFile(path) as z:
                names=z.namelist();actual={n:z.read(name+"/"+n) for n in REQUIRED}
        else:
            with tarfile.open(path,"r:gz") as t:
                names=t.getnames();actual={n:t.extractfile(name+"/"+n).read() for n in REQUIRED}
        if any(names.count(name+"/"+n)!=1 for n in REQUIRED) or actual!=expected:raise ValueError("Archived exact catalog assets differ.")
        # All registry-linked evidence paths must be represented in both
        # archives; not just the generated page or current local filesystem.
        catalog=json.loads(actual["database/schematic-test-cases.json"])
        evidence={v for c in catalog["cases"] for v in c.get("repo_evidence",[])}
        if any(names.count(name+"/"+v)!=1 for v in evidence):raise ValueError("Archived registered evidence absent or duplicated.")
        with TemporaryDirectory() as tmp:
            dest=Path(tmp)
            all_names=set(REQUIRED)|evidence
            for n in all_names:
                if n.startswith("/") or ".." in Path(n).parts or "\\" in n:
                    raise ValueError("Unsafe archive evidence path.")
            if fmt=="zip":
                with zipfile.ZipFile(path) as z:
                    for n in all_names:
                        target=dest/n;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(z.read(name+"/"+n))
            else:
                with tarfile.open(path,"r:gz") as t:
                    for n in all_names:
                        target=dest/n;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(t.extractfile(name+"/"+n).read())
            subprocess.run([sys.executable,str(dest/"scripts/build_source_catalog_page.py"),"--check"],cwd=dest,
                           capture_output=True,check=True,timeout=30)
        rows.append({"format":fmt,"offline_regeneration_check":True,"required_sha256":{n:digest(v) for n,v in actual.items()},"evidence_paths":len(evidence),"case_count":len(catalog["cases"])})
    return {"scope":"exact_local_archive_catalog_members_only_no_release_or_deployment","version":version,"rows":rows}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--package",type=Path,required=True);p.add_argument("--version",required=True);a=p.parse_args()
    print(json.dumps(check(a.package,a.version),indent=2,allow_nan=False))
