"""Offline reverse-bias depletion charge of one two-terminal bottom junction."""
from dataclasses import dataclass
from math import expm1, log1p, pow


def _between(value, low, high):
    return type(value) in (int, float) and low <= value <= high


@dataclass(frozen=True)
class ReverseJunction:
    c_zero_f: float
    potential_v: float
    grading: float

    def __post_init__(self):
        if (not _between(self.c_zero_f, 1e-15, 1e-5)
                or not _between(self.potential_v, .1, 5.)
                or not _between(self.grading, 0., .95)):
            raise ValueError("Expected a bounded reverse-junction capacitance, potential and grading.")

    def capacitance(self, reverse_bias_v: float) -> float:
        """Positive dQ/dV for cathode above anode."""
        if not _between(reverse_bias_v, 0., 12.):
            raise ValueError("Expected reverse bias V(cathode)-V(anode) in [0, 12] V.")
        return self.c_zero_f / pow(1. + reverse_bias_v / self.potential_v, self.grading)

    def charge_pair(self, reverse_bias_v: float) -> tuple[float, float]:
        """Return cathode and anode charge in coulombs, gauged at zero bias."""
        return self.transfer(0., reverse_bias_v)

    def transfer(self, was_v: float, now_v: float) -> tuple[float, float]:
        """Conservative terminal-local charge delta, including falling bias."""
        c_start = self.capacitance(was_v)
        if not _between(now_v, 0., 12.):
            raise ValueError("Expected reverse bias V(cathode)-V(anode) in [0, 12] V.")
        left = self.potential_v + was_v
        power = 1. - self.grading
        # Integrate around the starting bias rather than subtracting the
        # two absolute charges (which loses precision on small timesteps).
        q = c_start * left * expm1(power * log1p((now_v - was_v) / left)) / power
        return q, -q
