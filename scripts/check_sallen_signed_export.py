"""Per-input numerical correction gate; separate from MNA equivalence."""
from decimal import Decimal,localcontext
from hashlib import sha256
import math

from circuit2dsp.circuit_graph import to_netlist
from circuit2dsp.kicad_spice import read_uploaded_netlist
from circuit2dsp.second_order import (experimental_sallen_key_signed_delta_source,
                                      sallen_key_terms,second_order_model)
from circuit2vult.automatic import value
from scripts.check_mna_sallen_key import Stratum
from scripts.check_sallen_product_migration import qualify_candidate
from scripts.report_rc_fidelity import IMPLEMENTATION_LIMITS,within_implementation_limits


def signed_scope(data,graph):
    """Require the identical existing ideal unity-gain graph and bounded text."""
    if len(data)>65536:
        raise ValueError("Signed Sallen-Key precision requires a plain text deck up to 64 KiB.")
    independently_read=read_uploaded_netlist(data)
    if to_netlist(independently_read)!=to_netlist(graph):
        raise ValueError("Signed Sallen-Key input graph differs from the checked graph.")
    sallen_key_terms(independently_read)
    components=independently_read["components"]
    amp=next(part for part in components if part["kind"]=="o")
    out,minus,plus=(pin["node"] for pin in amp["pins"])
    stage,=set(independently_read["nodes"])-{"in","0",out,plus}
    # Recover reference values from exact original literals and
    # connectivity, rather than the candidate's rounded coefficients.
    terminals={(part["kind"],frozenset(pin["node"] for pin in part["pins"])):part
               for part in components if part["kind"]!="o"}
    parts=[terminals[key] for key in (("r",frozenset(("in",stage))),
                                     ("r",frozenset((stage,plus))),
                                     ("c",frozenset((stage,out))),
                                     ("c",frozenset((plus,"0"))))]
    with localcontext() as ctx:
        ctx.prec=96
        exact=[Decimal(f.numerator)/Decimal(f.denominator) for f in map(value,parts)]
    return Stratum("signed_sallen_key",*exact,tuple(part["literal"] for part in parts))


def signed_candidate(data,graph,ordinary_source,ordinary_measurement):
    """Qualify a numerical correction only after the existing product gate.

    Deliberately do not require equivalence to the known rounded source:
    the stricter independent decimal, ordinary AC, native impulse and long
    waveform checks are the correction gate. Existing MNA equivalence
    requirements are untouched and this is not an MNA export option.
    """
    case=signed_scope(data,graph)
    normalized=to_netlist(graph)
    kind,_,original=second_order_model(graph)
    errors=ordinary_measurement.get("errors",{})
    if (kind!="sallen_key" or ordinary_source!=original
            or ordinary_measurement.get("model")!="sallen_key"
            or ordinary_measurement.get("sample_rate_hz")!=48000
            or ordinary_measurement.get("source_sha256")!=sha256(ordinary_source.encode()).hexdigest()
            or ordinary_measurement.get("netlist_sha256")!=sha256(normalized.encode()).hexdigest()
            or not isinstance(errors,dict)
            or any(k not in errors or not isinstance(errors[k],(int,float))
                   or not math.isfinite(errors[k]) or errors[k]<0 for k in IMPLEMENTATION_LIMITS)
            or not within_implementation_limits(errors)):
        raise ValueError("Existing checked Sallen-Key measurement identity or limits differ.")
    source=experimental_sallen_key_signed_delta_source(graph)
    row={"name":case.name,"input_sha256":sha256(data).hexdigest(),"values":list(case.literals),
         "baseline":{"status":"passed"}}
    result=qualify_candidate(case,data,graph,ordinary_source,row,source_factory=lambda checked:source)
    return source,result
