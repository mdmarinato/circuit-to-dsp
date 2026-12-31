"""Experimental per-lane numerical window scoring, not physical qualification."""
from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction
from hashlib import sha256

from scripts.compare_physical_voltage import exact_number, require, NUMBER
from scripts.scoped_capture_trace import Trace, MAX_BYTES, MAX_ROWS


@dataclass(frozen=True)
class ScoreWindow:
    start: int
    count: int
    transport_delay: int
    model_delay: int


def runner_number(token):
    # The native runner serializes binary64 with .17g. Its startup/tail
    # values can be below the measurement decimal range; retain these
    # rather than treating them as zero or changing measured tolerances.
    require(len(token) <= 48 and NUMBER.fullmatch(token), "Invalid runner decimal.")
    value = Decimal(token)
    rep = value.as_tuple()
    require(len(rep.digits) <= 17 and -340 <= rep.exponent <= 24 and
            (value.is_zero() or -324 <= value.adjusted() <= 9),
            "Runner numeric precision or exponent outside binary64 bounds.")
    return Fraction(value)


def parse_prediction(raw, lanes, frames):
    require(isinstance(raw, bytes) and 0 < len(raw) <= MAX_BYTES,
            "Require bounded prediction bytes.")
    try:
        lines = raw.decode("ascii").split("\n")
    except UnicodeDecodeError as exc:
        raise ValueError("Expected ASCII prediction.") from exc
    if lines[-1] == "":
        lines.pop()
    require(type(frames) is int and 2 <= frames <= MAX_ROWS and len(lines) == frames + 1,
            "Prediction must retain the entire input frame count.")
    require(lines[0].removesuffix("\r") == ",".join(lanes),
            "Prediction lane header differs.")
    rows = []
    for line in lines[1:]:
        cells = line.removesuffix("\r").split(",")
        require(len(cells) == len(lanes), "Prediction lane count differs.")
        values = tuple(map(runner_number, cells))
        require(all(abs(v) <= 10**6 for v in values), "Prediction outside voltage bound.")
        rows.append(values)
    return tuple(rows)


def score_window(output, prediction, window, limits, uncertainties):
    """Compare explicit corresponding samples, without searching for alignment.

    Window indices refer to the shared input clock. The two nonnegative
    delays are independent predeclared offsets into measured and predicted
    output traces. The prediction must have been run across every frame.
    This helper does not authenticate the prediction or its provenance.
    """
    require(isinstance(output, Trace) and isinstance(window, ScoreWindow),
            "Require parsed trace and predeclared window.")
    require(all(type(v) is int for v in (window.start, window.count,
                                        window.transport_delay, window.model_delay)),
            "Window and delay fields must be integers.")
    frames = len(output.times)
    require(window.start >= 0 and window.count >= 1 and
            0 <= window.transport_delay <= MAX_ROWS and 0 <= window.model_delay <= MAX_ROWS and
            window.start + window.count + max(window.transport_delay, window.model_delay) <= frames,
            "Window and delays exceed retained frames.")
    lanes = output.lanes
    require(isinstance(limits, dict) and isinstance(uncertainties, dict) and
            set(limits) == set(uncertainties) == set(lanes),
            "Require one declared limit and uncertainty per output lane.")
    for lane in lanes:
        require(all(isinstance(v, Fraction) and 0 <= v <= 10**6 for v in
                    (limits[lane], uncertainties[lane])),
                "Voltage limits and uncertainties must be bounded nonnegative exact fractions.")
    predicted = parse_prediction(prediction, lanes, frames)
    results = {}
    for column, lane in enumerate(lanes):
        error = max(abs(exact_number(output.voltage_tokens[i + window.transport_delay][column]) -
                        predicted[i + window.model_delay][column])
                    for i in range(window.start, window.start + window.count))
        limit, uncertainty = limits[lane], uncertainties[lane]
        verdict = ("matched" if error + uncertainty <= limit else
                   "outside" if max(Fraction(0), error - uncertainty) > limit else "indeterminate")
        results[lane] = {"voltage_verdict": verdict, "max_abs_voltage_error_v": float(error),
                         "limit_v": float(limit), "uncertainty_v": float(uncertainty)}
    return {"scope": "numeric_window_only_unbound_prediction",
            "measured_sha256": output.sha256,
            "prediction_sha256": sha256(prediction).hexdigest(),
            "frames": frames, "score_start": window.start, "score_count": window.count,
            "transport_delay_samples": window.transport_delay,
            "model_delay_samples": window.model_delay, "lanes": results,
            "hardware_verified": False, "fit_verified": False, "independence_verified": False,
            "prediction_model_bound": False}
