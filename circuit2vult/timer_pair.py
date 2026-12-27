"""Bounded circuit compiler for a two-timer, non-retriggerable pulse oscillator.

C2D_ASTABLE and C2D_ONESHOT are idealized, explicitly supported primitives,
not general SPICE models or vendor NE556 macromodels.
"""

from dataclasses import dataclass
import math
import re

from .schmitt_factory import MAX_BYTES, positive

ASTABLE, ONESHOT = "c2d_astable", "c2d_oneshot"
NODE = re.compile(r"[a-z0-9_]+", re.ASCII)


def is_timer_pair(data):
    for line in data.splitlines():
        statement = line.partition(b";")[0].strip()
        if statement[:1].lower() != b"x":
            continue
        fields = statement.rsplit(None, 1)
        if len(fields) == 2 and len(fields[0]) > 1 and fields[1].lower() in (b"c2d_astable", b"c2d_oneshot"):
            return True
    return False


def trigger_division(period, width):
    # End-of-pulse is processed before a coincident incoming edge. Snap only
    # floating-point noise near an exact integer, not electrical tolerances.
    ratio = width / period
    nearest = round(ratio)
    if abs(ratio - nearest) <= 8 * math.ulp(ratio):
        return max(1, nearest)
    return max(1, math.ceil(ratio))


@dataclass(frozen=True)
class TimerPair:
    supply_volts: float
    charge_tau: float
    discharge_tau: float
    pulse_tau: float

    @property
    def first_fall(self):
        return math.log(3) * self.charge_tau

    @property
    def clock_period(self):
        return math.log(2) * (self.charge_tau + self.discharge_tau)

    @property
    def pulse_width(self):
        return math.log(3) * self.pulse_tau

    @property
    def division(self):
        return trigger_division(self.clock_period, self.pulse_width)

    @property
    def period(self):
        return self.division * self.clock_period

    @property
    def duty(self):
        return self.pulse_width / self.period


def compile_timer_pair(data):
    if not 0 < len(data) <= MAX_BYTES:
        raise ValueError("Expected a two-timer circuit of at most 8 KiB.")
    try:
        lines = data.decode("ascii").lower().splitlines()
    except UnicodeDecodeError as exc:
        raise ValueError("Two-timer circuits require ASCII text.") from exc
    rows = [line.split(";", 1)[0].strip() for line in lines[1:]
            if not line.lstrip().startswith("*")]
    rows = [row.split() for row in rows if row]
    if not rows or rows.pop() != [".end"]:
        raise ValueError("Expected a title and one circuit ending with .end.")
    devices, blocks, labels = {}, {}, set()
    for name, *args in rows:
        if not re.fullmatch(r"[rcvx][a-z0-9_]+", name, re.ASCII) or name in labels:
            raise ValueError("Unexpected device, directive or duplicate designator.")
        labels.add(name)
        if name.startswith("x"):
            if len(args) != 7 or args[-1] not in (ASTABLE, ONESHOT) or args[-1] in blocks:
                raise ValueError("Expected one explicit astable and one explicit one-shot.")
            nodes = args[:6]
            blocks[args[-1]] = nodes
        else:
            if len(args) != 3:
                raise ValueError("Expected a literal two-terminal R, C or supply.")
            nodes = args[:2]
            key = name[0], frozenset(nodes)
            if len(key[1]) != 2 or key in devices:
                raise ValueError("An expected branch is shorted or duplicated.")
            value = positive(args[2])
            if not 1e-12 <= value <= 1e12:
                raise ValueError("Component value outside the supported range.")
            devices[key] = value
        if not all(NODE.fullmatch(node) for node in nodes):
            raise ValueError("Use literal node names.")

    if set(blocks) != {ASTABLE, ONESHOT}:
        raise ValueError("Both timer blocks are required.")
    vdd, clock_cap, discharge, clock, reset_a, ground = blocks[ASTABLE]
    pulse_vdd, pulse_cap, trigger, output, reset_b, pulse_ground = blocks[ONESHOT]
    if (not (ground == pulse_ground == "0" and vdd == pulse_vdd == reset_a == reset_b
             and trigger == clock)
            or len({vdd, clock_cap, discharge, clock, ground, pulse_cap, output}) != 7):
        raise ValueError("Expected clock-out to trigger, both resets tied high and distinct timing/output nets.")
    expected = [
        ("v", frozenset((vdd, ground))),
        ("r", frozenset((vdd, discharge))), ("r", frozenset((discharge, clock_cap))),
        ("c", frozenset((clock_cap, ground))),
        ("r", frozenset((vdd, pulse_cap))), ("c", frozenset((pulse_cap, ground))),
    ]
    # The DC source is directional, unlike R and C.
    directed_supply = next((row[1:3] for row in rows if row[0].startswith("v")), [])
    if set(devices) != set(expected) or directed_supply != [vdd, ground]:
        raise ValueError("Expected only the scoped supply and RC timing branches, with positive supply polarity.")
    voltage, ra, rb, ca, rp, cp = (devices[key] for key in expected)
    model = TimerPair(voltage, (ra + rb) * ca, rb * ca, rp * cp)
    if (not 1 <= voltage <= 18 or not 20 <= 1 / model.period <= 4000
            or not model.division <= 32 or not .005 <= model.duty <= .995):
        raise ValueError("Pitch, pulse division, near-DC duty or supply outside this audio profile.")
    return model
