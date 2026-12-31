"""Validate a hashed, predeclared scoped capture window plan, not provenance."""
from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction
import json
import re

from scripts.compare_physical_voltage import exact_number, require
from scripts.check_daw_session_evidence import keys, no_duplicate_keys
from scripts.check_physical_capture_evidence import instant
from scripts.scoped_capture_trace import RATE, MAX_ROWS
from scripts.scoped_capture_score import ScoreWindow
from scripts.scoped_capture_attenuverter import OUTPUT_HEADER
from scripts.scoped_capture_native import digest
from scripts.scoped_capture_models import ATTENUVERTER, MODELS

PLAN_KIND = "scoped_attenuverter_capture_window_plan"
CLOCK = "time_grid_error_s"
VOLTAGE = tuple(lane + "_max_abs_voltage_error" for lane in OUTPUT_HEADER)
PLAN_BYTES = 262144


@dataclass(frozen=True)
class CapturePlan:
    model_sha256: str
    frames: int
    window: ScoreWindow
    criteria: dict
    clock_limit: Fraction
    voltage_limits: dict
    sha256: str
    model: object = ATTENUVERTER
    version: int = 1
    frozen_artifacts: dict | None = None
    frozen_utc: str | None = None


def decimal(value):
    require(type(value) in (int, Decimal), "Require explicit JSON number.")
    return exact_number(str(value))


def voltage_names(model):
    return tuple(lane + "_max_abs_voltage_error" for lane in model.output_channels)


def criteria_values(criteria, model=ATTENUVERTER):
    require(model in MODELS, "Unsupported scoped model.")
    require(isinstance(criteria, dict) and set(criteria) == {CLOCK, *voltage_names(model)},
            "Require exactly the clock and named voltage criteria.")
    values = {}
    for name, rule in criteria.items():
        keys(rule, {"operator", "value", "unit"}, "scope criterion")
        unit = "s" if name == CLOCK else "V"
        require(rule["operator"] == "<=" and rule["unit"] == unit, "Invalid scope criterion unit/operator.")
        val = decimal(rule["value"])
        require(0 <= val <= 10**6, "Invalid criterion bound.")
        values[name] = val
    require(values[CLOCK] < Fraction(1, 2 * RATE), "Clock limit must be below half a sample.")
    return values


def load_plan(raw, model=ATTENUVERTER):
    require(model in MODELS, "Unsupported scoped model.")
    require(isinstance(raw, bytes) and 0 < len(raw) <= PLAN_BYTES, "Require bounded plan bytes.")
    data = json.loads(raw, object_pairs_hook=no_duplicate_keys, parse_float=Decimal)
    require(isinstance(data, dict) and type(data.get("version")) is int and data["version"] in (1, 2),
            "Unexpected capture plan version.")
    fields = {"version", "kind", "model_sha256", "sample_rate_hz", "frames",
              "input_channels", "output_channels", "voltage_semantics", "window", "criteria"}
    if data["version"] == 2:
        fields.update(("frozen_artifacts", "frozen_utc"))
    keys(data, fields, "capture plan")
    require(data["kind"] == model.plan_kind, "Unexpected capture plan schema or kind.")
    frozen = data.get("frozen_artifacts")
    if data["version"] == 2:
        instant(data["frozen_utc"], "capture plan freeze time")
        keys(frozen, {"as_built_sha256", "calibration_sha256", "setup_sha256"}, "frozen artifacts")
        require(all(isinstance(v, str) and re.fullmatch("[a-f0-9]{64}", v) for v in frozen.values()) and
                len(set(frozen.values())) == 3, "Require distinct exact frozen artifact hashes.")
    model_sha = data["model_sha256"]
    require(isinstance(model_sha, str) and re.fullmatch("[a-f0-9]{64}", model_sha) and
            model_sha == digest(model.identity_bytes()), "Exact declared model differs.")
    require(type(data["sample_rate_hz"]) is int and data["sample_rate_hz"] == RATE,
            "Exact capture rate differs.")
    require(data["input_channels"] == list(model.input_channels) and data["output_channels"] == list(model.output_channels),
            "Exact ordered named channels required.")
    require(data["voltage_semantics"] == "declared_ac_deviation_v",
            "AC-deviation voltage semantics must be explicit; no DC correction.")
    frames = data["frames"]
    require(type(frames) is int and 2 <= frames <= MAX_ROWS, "Invalid declared full frame count.")
    w = data["window"]
    keys(w, {"start", "count", "transport_delay_samples", "model_delay_samples"}, "frozen window")
    require(all(type(v) is int for v in w.values()), "Frozen window needs integer indices.")
    window = ScoreWindow(w["start"], w["count"], w["transport_delay_samples"], w["model_delay_samples"])
    require(window.start >= model.minimum_settle and window.count >= 1 and 0 <= window.transport_delay < frames and
            window.model_delay == model.latency and
            window.start + window.count + max(window.transport_delay, window.model_delay) <= frames,
            "Frozen window/delay or minimum observed settling differs from model/frames.")
    values = criteria_values(data["criteria"], model)
    return CapturePlan(model_sha, frames, window, data["criteria"], values[CLOCK],
                       dict(zip(model.output_channels, (values[k] for k in voltage_names(model)))),
                       digest(raw), model, data["version"], frozen, data.get("frozen_utc"))


def bind_criteria(plan, criteria, uncertainties):
    """Require exact matching receipt criteria and explicit uncertainty units."""
    declared, receipt = criteria_values(plan.criteria, plan.model), criteria_values(criteria, plan.model)
    require(declared == receipt, "Receipt criteria differ from hashed plan.")
    require(isinstance(uncertainties, dict) and set(uncertainties) == set(declared),
            "Missing or extra calibration uncertainty.")
    values = {}
    for name, item in uncertainties.items():
        keys(item, {"value", "unit"}, "calibration uncertainty")
        require(item["unit"] == ("s" if name == CLOCK else "V"), "Calibration uncertainty unit differs.")
        value = decimal(item["value"])
        require(0 <= value <= 10**6, "Invalid calibration uncertainty.")
        values[name] = value
    require(values[CLOCK] <= plan.clock_limit, "Clock uncertainty alone exceeds declared limit.")
    return values[CLOCK], dict(zip(plan.model.output_channels, (values[k] for k in voltage_names(plan.model))))
