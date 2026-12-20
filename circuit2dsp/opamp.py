"""Explicit small-signal parameters shared by the exporter and AC reference."""

from dataclasses import dataclass
import math


@dataclass(frozen=True)
class DominantPole:
    gain: float
    gbw_hz: float

    def __post_init__(self):
        if not (1 < self.gain <= 1e9 and 0 < self.gbw_hz <= 1e9):
            raise ValueError(
                "Specify finite DC gain above 1 V/V and positive GBW in Hz, both at most 1e9."
            )
        if self.gbw_hz < 1:
            raise ValueError("GBW must be at least 1 Hz.")

    @property
    def pole_hz(self):
        return self.gbw_hz / self.gain

    def reference(self, name, output, minus, plus):
        # Internal names include periods outside the input node grammar.
        raw, pole = f"raw.{name}", f"pole.{name}"
        capacitance = 1 / (2 * math.pi * 1000 * self.pole_hz)
        return [
            f"E_{name} {raw} 0 {plus} {minus} {self.gain:.17g}",
            f"R.{name} {raw} {pole} 1k",
            f"C.{name} {pole} 0 {capacitance:.17g}",
            f"Ebuf_{name} {output} 0 {pole} 0 1",
        ]
