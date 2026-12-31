"""Actual one-driver isolation controls for retained LP 90 Hz idle refusal.

Reuse exact model/FIR and fresh-tone harness, zero only one explicit input
drive; preserve original simultaneous refusal. This is a source-model numeric
diagnostic, not actual wiring or hardware isolation.
"""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_filter2_high_rate_native import selected,source,compile_exact,harness as direct_harness,FRESH_LOW_TONES,AMPS
from scripts.check_len_filter2_high_rate_causal import harness as causal_harness,parse,BASE
from scripts.check_len_filter2_direct_causal import IDLE

DIRECT_SHA="5ca1877573928c71b5462eeac8112fbaa21365cb62238bf0d1d3f9199967bb2c"
CAUSAL_SHA="add3a581772ccb12e11c56949af16a0c22d2d563f6cc66845bbb8c715e2fd1c0"
RATE=1536000


def isolated_harness(text, driver, *, native):
    if driver not in (1,2):raise ValueError("Require explicit driver.")
    off=2 if driver==1 else 1
    token=f"  {'float' if native else 'double'} x{off}="
    lines=text.splitlines(keepends=True)
    indices=[i for i,line in enumerate(lines) if line.startswith(token)]
    if len(indices)!=1:raise ValueError("Exact drive seam differs.")
    lines[indices[0]]=token+("0.f;\n" if native else "0.;\n")
    return "".join(lines)


def measure():
    def verified(name,sha):
        raw=(ROOT/"database/source-revision-audits"/name).read_bytes()
        if sha256(raw).hexdigest()!=sha:raise ValueError("Exact simultaneous prior receipt differs.")
        return json.loads(raw)
    prior=verified("len-filter2-high-rate-native-holdout-432.json",DIRECT_SHA)
    causal=verified("len-filter2-high-rate-causal-holdout-431.json",CAUSAL_SHA)["result"]
    src=source(selected(),"lp",RATE)
    if sha256(src.encode()).hexdigest()!=next(v["identity"]["source_sha256"] for v in causal["hosts"] if v["mode"]=="lp"):
        raise ValueError("Exact prior source differs.")
    rows=[]
    for scope,base_harness in (("direct",direct_harness(RATE,FRESH_LOW_TONES)),
                                ("causal",causal_harness(RATE//BASE,FRESH_LOW_TONES))):
        native=scope=="direct"
        for d in (1,2):
            host=isolated_harness(base_harness,d,native=native)
            with compile_exact(src,host,RATE) as (exe,identity):
                raw=subprocess.check_output([str(exe)],timeout=180)
            vals,peak=parse(raw)
            # At 90 Hz row 2 (= second driver's first tone), out1 and out2
            # spectra. For driver 1 only, normalize by nominal amplitude of
            # the absent 90 Hz comparison tone solely to compare the prior
            # simultaneous idle metric, not a measured input transfer.
            residual=float(abs(vals[2,2])/(AMPS[0]/2))
            rows.append({"path":scope,"only_driver":d,"identity":identity,
                         "observation_sha256":sha256(raw).hexdigest(),"peak_v":peak,
                         "out1_90Hz_over_nominal_other_tone":residual,
                         "above_prior_idle_limit":residual>IDLE,
                         "absent_channel_peak_zero":peak[1 if d==1 else 0]==0})
    return {"scope":"actual_native_LP_isolated_drive_spectral_residual_diagnostic",
            "direct_receipt_sha256":DIRECT_SHA,"causal_receipt_sha256":CAUSAL_SHA,
            "original_idle_refusals_retained":True,"idle_limit_v_per_unit":IDLE,"rows":rows,
            "hardware_isolation_verified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
