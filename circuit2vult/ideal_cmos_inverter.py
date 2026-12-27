"""Emit a trusted, offline-only numeric fixture for a limited CMOS inverter."""
from dataclasses import dataclass
from enum import Enum
import math


class Initialization(Enum):
    ZERO_EXTERNAL_CHARGE = "zero_external_charge"
    OPERATING_POINT = "operating_point"


@dataclass(frozen=True)
class LoadedCMOS:
    """Ideal static MOS channels plus explicit external resistance and charge.

    Symmetric level-1 channels, fixed 27 C, source-tied bulk, positive local
    drain voltages, no series device resistances or device capacitances.
    Only the declared external output capacitor stores modeled charge.
    """

    vdd: float = 3.
    output_cap_f: float = 2e-9
    output_series_ohm: float = 1000.
    load_ohm: float = 2000.
    initialization: Initialization = Initialization.ZERO_EXTERNAL_CHARGE


def _checked(value, low, high):
    if type(value) not in (int, float) or not low <= value <= high or not math.isfinite(value):
        raise ValueError("CMOS fixture value is outside the qualified range.")
    return float(value)


def emit_loaded_cmos(fixture: LoadedCMOS) -> str:
    """Return a restricted ngspice deck. This never executes or writes it."""
    if type(fixture) is not LoadedCMOS or type(fixture.initialization) is not Initialization:
        raise ValueError("Use an explicit typed CMOS fixture and initial state.")
    vdd = _checked(fixture.vdd, 2.5, 3.5)
    cap = _checked(fixture.output_cap_f, 1e-9, 4e-9)
    series = _checked(fixture.output_series_ohm, 500., 2000.)
    load = _checked(fixture.load_ohm, 1e3, 3e3)
    zero = fixture.initialization is Initialization.ZERO_EXTERNAL_CHARGE
    return f"""Owned symmetric CMOS level 1 with declared external load and charge
VDD rail 0 {vdd:.16e}
VREF mid 0 {vdd/2:.16e}
VG gate 0 PWL(0 {vdd:.16e} 1u {vdd:.16e} 2u 0 10u 0 11u {vdd:.16e} 20u {vdd:.16e})
MP core gate rail rail PP W=80u L=40u
MN core gate 0 0 NN W=80u L=40u
.model PP PMOS (LEVEL=1 VTO=-.7 KP=.004 GAMMA=0 LAMBDA=0 IS=1e-30)
.model NN NMOS (LEVEL=1 VTO=.7 KP=.004 GAMMA=0 LAMBDA=0 IS=1e-30)
RS core out {series:.16e}
RL out mid {load:.16e}
CL out 0 {cap:.16e}{" IC=0" if zero else ""}
.temp 27
.options TNOM=27 METHOD=gear RELTOL=1e-8 ABSTOL=1e-12
.tran .5n 20u 0 .5n{" UIC" if zero else ""}
.end
"""
