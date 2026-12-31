"""Pinned official CLAP validator protocol audit on the frozen owned binaries."""
import argparse
from hashlib import sha256
import json
import re
from pathlib import Path
import subprocess

from scripts.build_plugin import DPF_REV, require_clean_guarded_dpf

ROOT=Path(__file__).resolve().parents[1]
VALIDATOR_SHA="d9a78bfe781719de450bc5013141496eb13e1d9a538c67de1b8d325628670dbf"
MODULES={
    "compressor":"cd80b92f603202d9fdc53e44b67ff3cd7263185bcc0ba3d9ed7e809b071783b5",
    "schmitt":"05b6e40b1eaa49fb8ea7a3ba7d1fd552a02c8963f62b88aa10211ed5bafcbb0d",
    "bmc011":"a3f5ac11b64c661ca0c1a3da5092b8fc460cafe2fb9af15a5fbf73611a9ed71a",
}


def digest(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def normalize(raw,paths):
    labels={str(Path(p).resolve()):name for name,p in paths.items()}
    out=[]
    for row in json.loads(raw)["results"]:
        if len(row["test"])!=1:
            raise ValueError("Unexpected validator test scope.")
        scope,spec=next(iter(row["test"].items()))
        name=labels.get(str(Path(spec["path"]).resolve()))
        if name is None:raise ValueError("Unowned validator result path.")
        status=row["status"];details=status["details"]
        if spec["test"]=="scan-time" and status["code"]=="success" and isinstance(details,str) and re.fullmatch(r"The plugin can be scanned in \d+ milliseconds?\.",details):
            details="Scan timing retained in the raw report."
        if spec["test"]=="process-audio-denormals" and status["code"]=="success" and (details is None or (isinstance(details,str) and re.fullmatch(r"The plugin took [0-9.]+x longer to process denormals",details))):
            details="Denormal timing retained in the raw report."
        out.append({"module":name,"scope":scope,"test":spec["test"],"status":status["code"],"details":details})
    out.sort(key=lambda r:(r["module"],r["scope"],r["test"]))
    keys={(r["module"],r["scope"],r["test"]) for r in out}
    if len(keys)!=len(out):raise ValueError("Duplicate validator result.")
    return out


def run_case(validator,root,label,paths,options=()):
    p=subprocess.run([str(validator),"--verbosity","warn","validate","--json","--jobs","2","--hide-output",
                      *options,*map(str,paths.values())],capture_output=True,timeout=180)
    (root/(label+".json")).write_bytes(p.stdout)
    (root/(label+".err")).write_bytes(p.stderr)
    (root/(label+".exit")).write_text(str(p.returncode)+"\n")
    return {"exit":p.returncode,"rows":normalize(p.stdout,paths)}


def checked(validator,dpf,modules,out,repeat):
    validator=Path(validator).resolve();dpf=Path(dpf).resolve();out=Path(out).resolve()
    if digest(validator)!=VALIDATOR_SHA:
        raise ValueError("Expected pinned official 0.4.1 Linux validator binary.")
    if subprocess.check_output([str(validator),"--version"],text=True).strip()!="clap-validator 0.4.1":
        raise ValueError("Validator version mismatch.")
    if subprocess.check_output(["git","-C",dpf,"rev-parse","HEAD"],text=True).strip()!=DPF_REV:
        raise ValueError("Exact pinned SDK required.")
    require_clean_guarded_dpf(dpf)
    if set(modules)!=set(MODULES):
        raise ValueError("Frozen compressor/Schmitt/BMC control population required.")
    modules={key:Path(path).resolve() for key,path in modules.items()}
    if any(digest(path)!=MODULES[key] for key,path in modules.items()):
        raise ValueError("Owned module digest mismatch.")
    out.mkdir(parents=True,exist_ok=False)
    source=ROOT/"plugins"/"clap_metadata_control.c"
    control={}
    for name,flags in (("metadata-good",[]),("metadata-bad",["-DC2_INVALID_METADATA"])):
        binary=out/(name+".clap")
        subprocess.run(["gcc","-std=c11","-Wall","-Wextra","-Werror","-fPIC","-shared",*flags,"-I",str(dpf),
                        str(source),"-o",str(binary)],check=True,timeout=60)
        control[name]=binary

    def measure(prefix):
        actual={k:modules[k] for k in ("compressor","schmitt")}
        full=run_case(validator,out,prefix+"supported",actual)
        params=run_case(validator,out,prefix+"params",modules,("--include","^param-conversions$"))
        remaining=run_case(validator,out,prefix+"schmitt-remainder",{"schmitt":modules["schmitt"]},("--exclude","^param-conversions$"))
        metadata=run_case(validator,out,prefix+"metadata",control,("--include","^descriptor-consistency$"))
        failures=[r for r in full["rows"] if r["status"] not in ("success","skipped")]
        required_population=(len(full["rows"])==88 and all(sum(r["module"]==k for r in full["rows"])==44 for k in actual))
        expected_crash=(len(failures)==1 and failures[0]["module"]=="schmitt" and failures[0]["test"]=="param-conversions" and failures[0]["status"]=="crashed")
        controls_ok=({r["module"]:r["status"] for r in params["rows"]}=={"compressor":"success","schmitt":"crashed","bmc011":"crashed"}
                     and len(params["rows"])==3 and params["exit"]!=0)
        expected_remaining=[r for r in full["rows"] if r["module"]=="schmitt" and r["test"]!="param-conversions"]
        remaining_ok=(remaining["exit"]==0 and remaining["rows"]==expected_remaining and len(remaining["rows"])==43 and
                      all(r["status"] in ("success","skipped") for r in remaining["rows"]))
        metadata_ok=(len(metadata["rows"])==2 and {r["module"]:r["status"] for r in metadata["rows"]}==
                     {"metadata-good":"success","metadata-bad":"failed"} and metadata["exit"]!=0)
        return {"scope":"protocol audit; not DAW, hardware or stable release admission","validator_sha256":VALIDATOR_SHA,
                "dpf_revision":DPF_REV,"module_sha256":MODULES,"control_source_sha256":digest(source),
                "metadata_sha256":{k:digest(v) for k,v in control.items()},"full":full,"parameterless_control":params,
                "schmitt_explicit_exclusion":remaining,"metadata_control":metadata,
                "full_qualified":required_population and full["exit"]==0 and not failures,
                "validator_crash_reproduced":bool(expected_crash and controls_ok),
                "remaining_matches_full":remaining_ok,"metadata_negative_refused":metadata_ok,
                "evidence_complete":bool(required_population and expected_crash and controls_ok and remaining_ok and metadata_ok)}
    report=measure("")
    (out/"summary.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    if repeat:
        r=measure("repeat-")
        (out/"summary-repeat.json").write_text(json.dumps(r,indent=2,allow_nan=False)+"\n")
        if r!=report:raise ValueError("Protocol status/details repeat mismatch.")
    return report


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("validator","dpf","compressor","schmitt","bmc011","out"):
        p.add_argument("--"+key,type=Path,required=True)
    p.add_argument("--repeat",action="store_true");a=p.parse_args()
    report=checked(a.validator,a.dpf,{k:getattr(a,k) for k in MODULES},a.out,a.repeat)
    print("evidence complete",report["evidence_complete"],"full qualification",report["full_qualified"])
    raise SystemExit(0 if report["evidence_complete"] else 1)


if __name__=="__main__":
    main()
