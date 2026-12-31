"""Reconcile MNA point witnesses and graph/probe identities before publication."""
from hashlib import sha256
import math
import re

import numpy as np

from circuit2dsp.circuit_graph import to_netlist
from scripts import check_mna_reduction as audit
from scripts.check_mna_native_render import HARNESS
from scripts.mna_waveform_receipt import SCHEMA,waveform_sha,validate_peak


def require(value,reason):
    if not value:
        raise ValueError(reason)


def digest(data):
    return sha256(data).hexdigest()


def sha(value):
    return type(value) is str and re.fullmatch(r"[a-f0-9]{64}",value) is not None


def finite(value):
    try:
        return type(value) in (int,float) and math.isfinite(value)
    except OverflowError:
        return False


def bounded(value,maximum=None):
    return finite(value) and value>=0 and (maximum is None or value<=maximum)


def close_number(recorded,actual):
    return bounded(recorded) and finite(actual) and math.isclose(recorded,actual,rel_tol=1e-12,abs_tol=1e-18)


def complex_trace(points,key):
    values=points.get(key)
    require(type(values) is list and len(values)==len(audit.HZ)
            and all(type(row) is list and len(row)==2 and all(finite(v) for v in row) for row in values),
            f"Malformed complex MNA point data: {key}.")
    pair=np.asarray(values,dtype=float)
    return pair[:,0]+1j*pair[:,1]


def native_identity(row):
    require(type(row) is dict and row.get("target")=="native C++17 IEEE binary32, FMA contraction off"
            and type(row.get("compiler")) is str and bool(row["compiler"])
            and sha(row.get("generated_cpp_sha256")) and sha(row.get("generated_header_sha256"))
            and row.get("harness_sha256")==digest(HARNESS.encode()),
            "Malformed native MNA target identity.")


def verify_probe(row,source,*,current,native_float):
    require(type(row) is dict and row.get("passed") is True
            and row.get("source_sha256")==digest(source.encode()) and sha(row.get("compiled_js_sha256"))
            and sha(row.get("impulse_js_sha256")),
            "MNA probe source identity or status differs.")
    points=row.get("frequency_points")
    keys={"unit","reference_re_im","js_re_im"}|({"native_re_im"} if native_float else set())
    require(type(points) is dict and points.keys()==keys and points.get("unit")==("A/V" if current else "V/V"),
            "MNA frequency point units or population differ.")
    reference=complex_trace(points,"reference_re_im")
    js=complex_trace(points,"js_re_im")
    key="peak_abs_error_a_per_v" if current else "peak_abs_error_v_per_v"
    other="peak_abs_error_v_per_v" if current else "peak_abs_error_a_per_v"
    expected=audit.compare(js,reference,current=current)
    require(other not in row and expected["passed"] and close_number(row.get(key),expected[key]),
            "MNA JS per-frequency limits or peak summary differ.")
    if native_float:
        native=row.get("native_float32")
        native_identity(native)
        actual=complex_trace(points,"native_re_im")
        waveform="waveform_delta_a_per_v" if current else "waveform_delta_v"
        other_waveform="waveform_delta_v" if current else "waveform_delta_a_per_v"
        limit=audit.NATIVE_WAVEFORM_A if current else audit.NATIVE_WAVEFORM_V
        with np.errstate(over="ignore",invalid="ignore"):
            peak=float(np.max(abs(actual-reference)))
            passed=np.allclose(actual,reference,atol=audit.NATIVE_CURRENT_ATOL if current else audit.NATIVE_VOLTAGE_ATOL,
                               rtol=audit.NATIVE_RTOL)
        require(native.get("passed") is True and other not in native and other_waveform not in native
                and passed and close_number(native.get(key),peak) and bounded(native.get(waveform),limit),
                "MNA native per-frequency limits, peak or waveform summary differ.")
        require(sha(native.get("impulse_native_sha256")),"MNA native waveform hash missing.")
        validate_peak(native.get("waveform_witness"),native.get(waveform),unit="A/V" if current else "V",
                      samples=audit.SAMPLES,limit=limit,left_sha=native["impulse_native_sha256"],
                      right_sha=row["impulse_js_sha256"])
    else:
        require("native_float32" not in row,"Unexpected native MNA evidence.")
    return reference


def expected_probes(graph,model,*,rlc):
    reducer=audit.reduce_independent_storage if rlc else audit.reduce_independent_capacitors
    nodes={index:name for name,index in model.node_map.items() if name in graph["nodes"]}
    probes={}
    for name in graph["nodes"]:
        if name not in ("0","in"):
            probes["node:"+name]=(reducer(model,name).source(),None,False)
    branches=[("capacitor",b) for b in model.capacitor_branches]
    if rlc:
        branches += [("inductor",b) for b in model.inductor_branches]
    for kind,branch in branches:
        orientation=(nodes[branch.positive],nodes[branch.negative])
        probes[kind+":"+branch.name]=(reducer(model,branch.name,probe=kind).source(),orientation,kind=="inductor")
    return probes


def validate_frequency_receipt(row,data,graph,source,*,rlc,native_float):
    """Re-derive the audited graph and proof points; do not rerun simulation."""
    independent,model=audit.checked_rlc_model(data) if rlc else audit.checked_model(data)
    normalized=to_netlist(graph)
    require(to_netlist(independent)==normalized,"MNA checked input graph differs.")
    limits={"absolute_v_per_v":audit.ATOL,"relative":audit.RTOL,"product_waveform_abs_v":1e-10,
            **({"absolute_a_per_v":audit.CURRENT_ATOL} if rlc else {})}
    impulse=np.zeros(audit.SAMPLES);impulse[0]=1.
    require(type(row) is dict and row.get("status")=="passed" and row.get("profile")==("rlc" if rlc else "rc")
            and row.get("scope")== (audit.RLC_SCOPE if rlc else audit.SCOPE)
            and row.get("frequency_points_schema")=="complex-pairs-v1"
            and row.get("waveform_witness_schema")==SCHEMA
            and row.get("impulse_stimulus_sha256")==waveform_sha(impulse)
            and row.get("input_sha256")==digest(data)
            and row.get("netlist_sha256")==digest(normalized.encode())
            and row.get("product_source_sha256")==digest(source.encode())
            and row.get("sample_rate_hz")==audit.FS and row.get("impulse_samples")==audit.SAMPLES
            and row.get("limits")==limits,
            "MNA receipt scope, limits or artifact identity differs.")
    expected_mapped=audit.FS/np.pi*np.tan(np.pi*audit.HZ/audit.FS)
    for key,values in (("frequencies_hz",audit.HZ),("mapped_hz",expected_mapped)):
        supplied=row.get(key)
        require(type(supplied) is list and len(supplied)==len(values)
                and all(finite(x) and x>0 for x in supplied)
                and np.allclose(np.asarray(supplied,dtype=float),values,rtol=1e-12,atol=1e-12),
                "MNA receipt frequency grid differs.")
    native_limits={"absolute_v_per_v":audit.NATIVE_VOLTAGE_ATOL,"absolute_a_per_v":audit.NATIVE_CURRENT_ATOL,
                   "relative":audit.NATIVE_RTOL,"waveform_abs_v":audit.NATIVE_WAVEFORM_V,
                   "waveform_abs_a_per_v":audit.NATIVE_WAVEFORM_A}
    require(row.get("native_float32_limits")==native_limits if native_float else "native_float32_limits" not in row,
            "MNA native limits differ.")
    expected=expected_probes(independent,model,rlc=rlc)
    probes=row.get("probes")
    require(type(probes) is dict and probes.keys()==expected.keys(),"MNA receipt probe population differs.")
    references={}
    for name,(probe_source,orientation,current) in expected.items():
        probe=probes[name]
        require(type(probe) is dict,"Malformed MNA probe.")
        if orientation is not None:
            require((probe.get("positive"),probe.get("negative"))==orientation,"MNA branch orientation differs.")
        else:
            require("positive" not in probe and "negative" not in probe,"Unexpected node orientation.")
        references[name]=verify_probe(probe,probe_source,current=current,native_float=native_float)
    product=row.get("product")
    reference=verify_probe(product,source,current=False,native_float=native_float)
    require(np.array_equal(reference,references["node:out"]),"MNA product/output reference points differ.")
    require(bounded(product.get("waveform_delta_v"),1e-10),"MNA product waveform exceeds limit.")
    validate_peak(product.get("product_waveform_witness"),product.get("waveform_delta_v"),
                  unit="V",samples=audit.SAMPLES,limit=1e-10,left_sha=product["impulse_js_sha256"],
                  right_sha=probes["node:out"]["impulse_js_sha256"])
    require(bounded(product.get("native_product_delta_v"),audit.NATIVE_WAVEFORM_V) if native_float
            else "native_product_delta_v" not in product,"MNA native product waveform exceeds limit.")
    if native_float:
        validate_peak(product.get("native_product_witness"),product.get("native_product_delta_v"),
                      unit="V",samples=audit.SAMPLES,limit=audit.NATIVE_WAVEFORM_V,
                      left_sha=product["native_float32"]["impulse_native_sha256"],
                      right_sha=probes["node:out"]["native_float32"]["impulse_native_sha256"])
    else:
        require("native_product_witness" not in product,"Unexpected native product witness.")
    return len(probes)
