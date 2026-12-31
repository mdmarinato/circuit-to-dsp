"""Generate reproducible SPICE decks for the circuit2vult comparison benches."""

import argparse
import json
import math
import subprocess
from pathlib import Path
import sys

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from circuit2dsp.spice_runtime import load_spice
from circuit2dsp.circuit_graph import is_spice_end_record, normalize_record_text


def reference_statements(netlist):
    """Validate the authored benchmark envelope before discarding its delimiters."""
    error = "Use one complete .netlist/.end reference deck."
    if not isinstance(netlist, str):
        raise ValueError(error)
    rows = normalize_record_text(netlist).strip().splitlines()
    if (len(rows) < 3 or rows[0].strip().lower() != ".netlist"
            or rows[-1].strip().lower() != ".end"):
        raise ValueError(error)
    statements = [row for row in rows[1:-1] if row.strip()]
    if (not any(not row.lstrip().startswith("*") for row in statements)
            or any(is_spice_end_record(row) or row.split(None, 1)[0].lower() == ".netlist"
                   for row in statements)):
        raise ValueError(error)
    return statements


def ac_deck(netlist, title="Linear test circuit", sweep=False, *, opamp=None):
    """Wrap a workbench netlist with the unity AC stimulus used in verification."""
    lines = [title, "VIN in 0 AC 1"]
    for statement in reference_statements(netlist):
        name, *pins = statement.split()
        # Bare VR names are the workbench rheostat convention. Explicit
        # SPICE voltage-source excitation (including VREF and VRAMP) must
        # not be silently converted into a passive resistor.
        source_keywords = {"AC", "DC", "PULSE", "SIN", "EXP", "PWL", "SFFM", "AM",
                           "TRNOISE", "TRRANDOM"}
        explicit_excitation = any(token.upper().split("(", 1)[0] in source_keywords
                                  for token in pins[2:])
        if name.upper().startswith("VR") and not explicit_excitation:
            statement = "R" + statement.strip()
        if name.upper().startswith("O"):
            output, minus, plus = pins
            if opamp:
                lines.extend(opamp.reference(name, output, minus, plus))
                continue
            statement = f"E{name} {output} 0 {plus} {minus} 1e9"
        lines.append(statement)
    if sweep:
        lines.append(".ac dec 100 20 40000")
    return "\n".join([*lines, ".end", ""])


def ac_responses(variants, frequencies, *, probes=None, opamp=None, current_probes=(), voltage_current_probes=()):
    """Return OUT by default, or node voltages then explicit inductor currents.

    Explicit current probes are positive from the first inductor terminal
    to the second, as reported by ngspice. No arbitrary vector expressions
    are accepted. Explicit independent V / controlled E current probes
    are separate from the inductor list, with the same positive-terminal
    orientation. The existing voltage-only interface is unchanged.
    """
    nodes = ("out",) if probes is None else tuple(probes)
    currents = tuple(current_probes)
    voltage_currents=tuple(voltage_current_probes)
    if (not nodes or any(type(n) is not str or not n.isascii() or not n.isalnum() for n in nodes)
            or any(type(n) is not str or not n.isascii() or not n.isalnum() or not n.lower().startswith("l")
                   for n in currents)
            or any(type(n) is not str or not n.isascii() or not n.isalnum() or n[0].lower() not in ("v","e")
                   for n in voltage_currents)
            or len({n.casefold() for n in (*currents,*voltage_currents)})!=len(currents)+len(voltage_currents)):
        raise ValueError("Use distinct simple AC node, inductor and explicit voltage-branch names.")
    vector_names = [f"v({node})" for node in nodes] + [f"i({name})" for name in (*currents,*voltage_currents)]
    # ngspice options can survive loading the next circuit in a shared
    # library (e.g. CSHUNT). Run every reference deck in a fresh worker
    # instead of trying to reset an incomplete list of global settings.
    frequencies=[float(f) for f in frequencies]
    if not frequencies or not all(math.isfinite(f) and f>0 for f in frequencies):
        raise ValueError("AC frequencies must be finite and positive.")
    responses={}
    root=Path(__file__).resolve().parents[1]
    for name,netlist in variants.items():
        request={"deck":ac_deck(netlist,opamp=opamp),"frequencies":frequencies,"vectors":vector_names}
        try:
            result=subprocess.run([sys.executable,"-m","scripts.spice_ac_worker"],
                                  input=json.dumps(request,allow_nan=False),text=True,capture_output=True,
                                  cwd=root,check=True,timeout=120)
        except subprocess.SubprocessError as exc:
            raise ValueError("Isolated ngspice AC reference failed.") from exc
        try:
            raw=json.loads(result.stdout)
            if type(raw) is not list or len(raw)!=len(frequencies):
                raise ValueError("Incomplete isolated ngspice response.")
            readings=[]
            for row in raw:
                if (type(row) is not list or len(row)!=len(vector_names)
                        or any(type(pair) is not list or len(pair)!=2
                               or any(type(v) not in (int,float) or not math.isfinite(v) for v in pair)
                               for pair in row)):
                    raise ValueError("Malformed isolated ngspice response.")
                values=[complex(*pair) for pair in row]
                readings.append(values[0] if probes is None and not currents and not voltage_currents else values)
        except (ValueError,TypeError,OverflowError) as exc:
            raise ValueError("Incomplete isolated ngspice response.") from exc
        responses[name]=readings
    return responses


def korg_variants(audit):
    if audit["netlist"] is None:
        raise ValueError("Only an intact audited Korg branch can be exported.")
    netlist = audit["netlist"]
    # Use the named component, so other instances of the same value stay intact.
    parts = [line.split() for line in netlist.splitlines()]
    c21, = [fields for fields in parts if fields and fields[0] == "C21"]
    nominal = c21[-1]
    doubled = "6600p"
    if nominal != "3300p":
        raise ValueError("The Korg comparison expects nominal C21 = 3300p.")
    variant = [" ".join([*fields[:-1], doubled]) if fields is c21 else " ".join(fields)
               for fields in parts]
    return {nominal: netlist, doubled: "\n".join(variant)}


if __name__ == "__main__":
    from circuit2dsp.monotron_audit import audit_monotron

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Directory for the two Korg AC decks.")
    args = parser.parse_args()
    variants = korg_variants(audit_monotron())
    args.output.mkdir(parents=True, exist_ok=True)
    for capacitance, netlist in variants.items():
        path = args.output / f"korg-c21-{capacitance}.cir"
        path.write_text(ac_deck(netlist, f"Korg audited branch C21={capacitance}", sweep=True))
        print(path)


def diode_traces(netlist, stimulus, sample_rate, *, sweep=True):
    """Preserve the original single-output API for compiled Vult checks."""
    drive, dc, audio = diode_probes(netlist, stimulus, sample_rate, ("out",), sweep=sweep)
    return drive, None if dc is None else dc["out"], audio["out"]


def diode_probes(netlist, stimulus, sample_rate, probes, *, sweep=True):
    """Measure node voltages at the PWL knots, optionally preceded by a DC sweep.

    A reactive deck starts at zero bias, independently of any previous run.
    Its capacitor history must not inherit the end of a DC sweep.
    """
    import numpy as np
    from circuit2dsp.diodes import MODELS
    from circuit2dsp.circuit_graph import NODE

    probes = tuple(probes)
    if (not probes or len(set(probes)) != len(probes)
            or any(type(node) is not str or not NODE.fullmatch(node) or node in {"0", "in"} for node in probes)):
        raise ValueError("Use distinct internal probe names.")
    stimulus = np.asarray(stimulus, dtype=float)
    if (stimulus.ndim != 1 or len(stimulus) < 2 or not np.isfinite(stimulus).all()
            or not np.isfinite(sample_rate) or sample_rate <= 0):
        raise ValueError("Supply finite PWL samples and a positive sample rate.")
    if not sweep and stimulus[0] != 0:
        raise ValueError("Reactive comparisons must start at zero input.")

    times = np.arange(len(stimulus)) / sample_rate
    lines = ["Diode comparison", "VIN in 0 DC 0 PWL("]
    lines.extend(f"+ {t:.16g} {v:.16g}" for t, v in zip(times, stimulus))
    lines.extend(["+ )", *reference_statements(netlist), ".temp 27",
                  ".options tnom=27 reltol=1e-8 abstol=1e-14 vntol=1e-10"])
    lines.extend(f".model {model} D(IS={current} N={emission})"
                 for model, (current, emission) in MODELS.items())
    request={"deck":"\n".join([*lines,".end",""]),"stimulus":stimulus.tolist(),
             "sample_rate":float(sample_rate),"probes":list(probes),"sweep":bool(sweep)}
    root=Path(__file__).resolve().parents[1]
    try:
        result=subprocess.run([sys.executable,"-m","scripts.spice_transient_worker"],
                              input=json.dumps(request,allow_nan=False),text=True,capture_output=True,
                              cwd=root,check=True,timeout=180)
    except subprocess.SubprocessError as exc:
        raise ValueError("Isolated ngspice transient reference failed.") from exc
    try:
        raw=json.loads(result.stdout)
        if type(raw) is not dict or raw.keys()!={"dc_in","dc_out","audio"}:
            raise ValueError("Malformed isolated transient reference.")
        def trace(x,length):
            if (type(x) is not list or len(x)!=length
                    or any(type(v) not in (int,float) or not math.isfinite(v) for v in x)):
                raise ValueError("Incomplete isolated transient samples.")
            return np.asarray(x,dtype=float)
        def traces(x,length):
            if type(x) is not dict or x.keys()!=set(probes):
                raise ValueError("Incomplete isolated transient probe set.")
            return {node:trace(x[node],length) for node in probes}
        dc_in=dc_out=None
        if sweep:
            dc_in=trace(raw["dc_in"],201)
            dc_out=traces(raw["dc_out"],201)
            if not np.allclose(dc_in,np.linspace(-1,1,201),atol=1e-9,rtol=0):
                raise ValueError("Unexpected isolated DC sweep.")
        elif raw["dc_in"] is not None or raw["dc_out"] is not None:
            raise ValueError("Unexpected isolated DC data.")
        return dc_in,dc_out,traces(raw["audio"],len(stimulus))
    except (ValueError,TypeError,OverflowError) as exc:
        raise ValueError("Incomplete isolated ngspice transient response.") from exc
