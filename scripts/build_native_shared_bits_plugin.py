"""Build only the three preregistered diagnostic exact-bit fan-out policies."""
from hashlib import sha256

from scripts import build_native_shared_plugin as shared_builder
from scripts import check_native_bits_policy as policy
from scripts import check_native_shared_observations as shared
from scripts import check_native_shared_bits_policy as shared_bits
from scripts import check_native_quantization_feedback as feedback

SELECTIONS=(("rc:0",192000,"ordinary"),
            ("holdout_rlc_high_moderate:0",384000,"prewarp"),
            ("holdout_rlc_low_moderate:0",384000,"ordinary"))
SCHEMA="diagnostic-shared-bits-fanout-v1"
DPF_REV=shared_builder.DPF_REV


def owned_sources(selection):
    if selection not in SELECTIONS:
        raise ValueError("Only frozen exact-bit diagnostic selections allowed.")
    name,rate,mode=selection
    case=next(c for c in policy.rates.population()+policy.holdout.population() if c.name==name)
    if case.outputs[0]!="C":raise ValueError("Frozen capacitor lane differs.")
    source=shared.shared_source(case,rate,mode)
    host=shared_bits.shared_bit_harness(rate//48000,len(case.outputs),"policy")
    if host.count("int main(){")!=1:raise ValueError("Unexpected standalone boundary.")
    host=host.split("int main(){",1)[0]
    for old,new in (("static size_t calls=0;\n",""),("      ++calls;\n",""),
                    ("std::array<float,N> process(float x, std::array<double,N>& preout) {",
                     "std::array<float,N> process(float x) {"),("    preout=out;\n","")):
        host=feedback.replace_once(host,old,new)
    identity=sha256((SCHEMA+"\n"+str(selection)+"\n"+source+"\n"+host).encode()).hexdigest()
    return case,source,host,identity,"C2DiagSharedBits"+identity[:12]


def build(selection,dpf,work):
    return shared_builder._build_owned(selection,dpf,work,owned_sources(selection),SCHEMA)


def validate(selection,folder,receipt):
    return shared_builder._validate_owned(selection,folder,receipt,owned_sources(selection),SCHEMA)
