"""Bounded peak-pair witnesses for deterministic diagnostic waveforms."""
from hashlib import sha256
import math
import re

import numpy as np

SCHEMA="peak-pair-f64le-v1"


def waveform_sha(values):
    values=np.asarray(values,dtype="<f8")
    if values.ndim!=1 or not len(values) or not np.isfinite(values).all():
        raise ValueError("Waveform hash requires finite one-dimensional samples.")
    return sha256(values.tobytes()).hexdigest()


def peak_witness(left,right,*,unit):
    left=np.asarray(left,dtype=float);right=np.asarray(right,dtype=float)
    if left.shape!=right.shape:
        raise ValueError("Waveform witness requires matching sample counts.")
    lh,rh=waveform_sha(left),waveform_sha(right)
    delta=np.abs(left-right)
    if not np.isfinite(delta).all():
        raise ValueError("Nonfinite waveform discrepancy.")
    i=int(np.argmax(delta))
    return {"unit":unit,"samples":len(left),"index":i,"left":float(left[i]),"right":float(right[i]),
            "left_sha256":lh,"right_sha256":rh,"peak_abs":float(delta[i])}


def valid_sha(value):
    return type(value) is str and re.fullmatch(r"[0-9a-f]{64}",value) is not None


def finite(value):
    try:
        return type(value) in (int,float) and math.isfinite(value)
    except OverflowError:
        return False


def validate_peak(witness,metric,*,unit,samples,limit,left_sha=None,right_sha=None):
    """Reconcile the recorded maximum pair and trace hashes, not full traces."""
    keys={"unit","samples","index","left","right","left_sha256","right_sha256","peak_abs"}
    if (type(witness) is not dict or witness.keys()!=keys or witness.get("unit")!=unit
            or type(witness.get("samples")) is not int or witness["samples"]!=samples
            or type(witness.get("index")) is not int or not 0<=witness["index"]<samples
            or not all(finite(witness[k]) for k in ("left","right","peak_abs"))
            or not finite(metric) or not 0<=metric<=limit
            or not 0<=witness["peak_abs"]<=limit
            or not valid_sha(witness["left_sha256"]) or not valid_sha(witness["right_sha256"])
            or left_sha is not None and witness["left_sha256"]!=left_sha
            or right_sha is not None and witness["right_sha256"]!=right_sha
            or not math.isclose(witness["peak_abs"],metric,rel_tol=1e-12,abs_tol=1e-18)
            or not math.isclose(abs(witness["left"]-witness["right"]),metric,rel_tol=1e-12,abs_tol=1e-18)):
        raise ValueError("Waveform peak witness or trace identity differs.")
    return witness
