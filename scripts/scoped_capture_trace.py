"""Bounded timestamped named-lane transport for scoped capture rehearsals.

No acquisition, model execution, calibration or physical verdict is performed.
Keep the full trace (including warm-up) and original voltage token spelling.
"""
from dataclasses import dataclass
from fractions import Fraction
from hashlib import sha256
import re

from scripts.compare_physical_voltage import exact_number, require

RATE = 48000
MAX_ROWS = 65536
MAX_BYTES = 16 * 1024 * 1024
LANE = re.compile(r"[A-Za-z][A-Za-z0-9_]{0,31}")


@dataclass(frozen=True)
class Trace:
    lanes: tuple
    times: tuple
    voltage_tokens: tuple
    sha256: str

    def runner_csv(self):
        """Remove only time and SI header suffix; preserve all input rows."""
        return (",".join(self.lanes) + "\n" +
                "".join(",".join(row) + "\n" for row in self.voltage_tokens)).encode("ascii")


def parse_trace(raw, lanes, *, input_trace=False):
    require(isinstance(lanes, tuple) and 1 <= len(lanes) <= 6 and
            all(isinstance(lane, str) and LANE.fullmatch(lane) for lane in lanes) and
            len({lane.casefold() for lane in lanes}) == len(lanes),
            "Require unique explicit ordered lane names.")
    require(isinstance(raw, bytes) and 0 < len(raw) <= MAX_BYTES,
            "Require bounded trace bytes.")
    try:
        lines = raw.decode("ascii").split("\n")
    except UnicodeDecodeError as exc:
        raise ValueError("Expected ASCII trace.") from exc
    if lines[-1] == "":
        lines.pop()
    require(3 <= len(lines) <= MAX_ROWS + 1, "Invalid trace frame count.")
    expected = "time_s," + ",".join(lane + "_v" for lane in lanes)
    require(lines[0].removesuffix("\r") == expected, "Exact ordered SI lane header required.")
    times, rows = [], []
    bound = Fraction(1, 10) if input_trace else Fraction(10**6)
    for line in lines[1:]:
        cells = line.removesuffix("\r").split(",")
        require(len(cells) == len(lanes) + 1, "Missing or extra trace lane.")
        t = exact_number(cells[0])
        require(abs(t) <= 10**9 and (not times or t > times[-1]),
                "Invalid or nonascending trace timestamp.")
        values = tuple(cells[1:])
        require(all(abs(exact_number(v)) <= bound for v in values),
                "Trace voltage exceeds declared bounds.")
        times.append(t)
        rows.append(values)
    trace = Trace(lanes, tuple(times), tuple(rows), sha256(raw).hexdigest())
    if input_trace:
        require(len(trace.runner_csv()) <= 8 * 1024 * 1024, "Runner CSV exceeds byte limit.")
    return trace


def validate_shared_grid(inputs, outputs, *, rate, clock_limit, clock_uncertainty):
    """Check exact cross-lane time identity and frozen local/cumulative clock bound."""
    require(type(rate) is int and rate == RATE, "Only explicit 48000 Hz; no resampling.")
    require(isinstance(inputs, Trace) and isinstance(outputs, Trace) and
            inputs.times == outputs.times, "Input and output time grids differ.")
    dt = Fraction(1, rate)
    require(isinstance(clock_limit, Fraction) and isinstance(clock_uncertainty, Fraction) and
            0 <= clock_uncertainty <= clock_limit < dt / 2, "Invalid frozen clock bounds.")
    clock_error = max(max(abs(b - a - dt) for a, b in zip(inputs.times, inputs.times[1:])),
                      max(abs(t - inputs.times[0] - i * dt) for i, t in enumerate(inputs.times)))
    require(clock_error + clock_uncertainty <= clock_limit, "Trace clock exceeds frozen bound.")
    return clock_error
