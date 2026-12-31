"""Explicit offline active full-sample graph conservation, no product scope change."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess

import numpy as np

from scripts import check_mna_active_conservation as active
from scripts import check_mna_time_conservation as time_study
from scripts.check_mna_native_render import series_nonimpulse_stimulus

SCOPE="active discrete graph conservation; unchanged scalar observations; no product change"
TRACE_FORMAT="active case order, sorted probe labels, reference/js/native, float64 little-endian, 4096 samples"
COUNTS=(7,7,9,10,9,10)


def run(*,retain=None):
    rows=[]
    for case in active.POPULATION:
        try:
            rows.append(time_study.measure(case,active.build(case),retain=retain,allow_active=True))
        except (ValueError,OSError,RuntimeError,subprocess.SubprocessError,np.linalg.LinAlgError) as exc:
            rows.append({"name":case.name,"status":"blocked","reason":str(exc)})
    return {"scope":SCOPE,"population":len(rows),
            "status":"passed" if all(row["status"]=="passed" for row in rows) else "incomplete",
            "cases":rows}


def trace_payload(retained):
    """Encode the original 52 graph observations; no partial population file."""
    if len(retained)!=len(active.POPULATION):
        raise ValueError("Cannot emit incomplete active trace population.")
    samples=len(series_nonimpulse_stimulus())
    payload=[]
    for case,count,(name,probes) in zip(active.POPULATION,COUNTS,retained,strict=True):
        if name!=case.name or len(probes)!=count:
            raise ValueError("Active trace case or probe count differs.")
        for label in sorted(probes):
            for key in ("reference","js","native"):
                data=np.asarray(probes[label][key],dtype="<f8")
                if data.shape!=(samples,) or not np.isfinite(data).all():
                    raise ValueError("Invalid active temporal trace.")
                payload.append(data.tobytes())
    return b"".join(payload)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trace-file",type=Path,help="Optional new active trace file for verification")
    args=parser.parse_args()
    retained=[] if args.trace_file else None
    report=run(retain=retained)
    if retained is not None:
        payload=trace_payload(retained)
        with args.trace_file.open("xb") as stream:
            stream.write(payload)
        report.update(trace_format=TRACE_FORMAT,trace_payload_bytes=len(payload),
                      trace_payload_sha256=sha256(payload).hexdigest())
    print(json.dumps(report,indent=2,allow_nan=False))
    raise SystemExit(0 if report["status"]=="passed" else 1)


if __name__=="__main__":
    main()
