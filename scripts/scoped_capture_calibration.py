"""Check explicit calibration declaration for a fixed shared-clock capture plan.

The declaration remains operator supplied; hashes and matching fields do not
verify the instrument, source/load setup, calibration or physical provenance.
"""
from decimal import Decimal
import json

from scripts.check_daw_session_evidence import keys, no_duplicate_keys, nonempty
from scripts.check_physical_capture_evidence import instant
from scripts.compare_physical_voltage import require
from scripts.scoped_capture_plan import bind_criteria, PLAN_BYTES
from scripts.scoped_capture_native import digest

KIND = "scoped_attenuverter_calibration_declaration"


def bind_calibration(raw, plan, calibration, criteria):
    require(isinstance(raw, bytes) and 0 < len(raw) <= PLAN_BYTES,
            "Require bounded calibration declaration.")
    keys(calibration, {"instrument", "performed_utc", "record", "uncertainty"}, "receipt calibration")
    keys(calibration["record"], {"path", "sha256"}, "calibration record")
    require(digest(raw) == calibration["record"]["sha256"], "Calibration declaration hash differs.")
    d = json.loads(raw, object_pairs_hook=no_duplicate_keys, parse_float=Decimal)
    keys(d, {"version", "kind", "instrument", "performed_utc", "clock_id",
             "channel_mapping", "transport_delay_samples", "transport_basis",
             "voltage_semantics", "baseline_method", "uncertainty"}, "calibration declaration")
    require(type(d["version"]) is int and d["version"] == 1 and d["kind"] == plan.model.calibration_kind,
            "Unexpected calibration schema or kind.")
    require(nonempty(d, "instrument") == nonempty(calibration, "instrument") and
            instant(d["performed_utc"], "calibration timestamp") ==
            instant(calibration["performed_utc"], "receipt calibration timestamp"),
            "Instrument or calibration timestamp differs.")
    nonempty(d, "clock_id")
    nonempty(d, "transport_basis")
    nonempty(d, "baseline_method")
    require(d["voltage_semantics"] == "declared_ac_deviation_v",
            "AC-deviation baseline must be explicitly declared; no inferred offsets.")
    require(type(d["transport_delay_samples"]) is int and
            d["transport_delay_samples"] == plan.window.transport_delay,
            "Calibration transport delay differs from predeclared plan.")
    mapping = d["channel_mapping"]
    lanes = set(plan.model.input_channels + plan.model.output_channels)
    require(isinstance(mapping, dict) and set(mapping) == lanes,
            "Calibration needs every named input and output lane.")
    channels = [nonempty(mapping, lane) for lane in lanes]
    require(len({v.strip().casefold() for v in channels}) == len(lanes),
            "Instrument channels must be distinct.")
    declared_clock, declared_volts = bind_criteria(plan, criteria, d["uncertainty"])
    receipt_clock, receipt_volts = bind_criteria(plan, criteria, calibration["uncertainty"])
    require((declared_clock, declared_volts) == (receipt_clock, receipt_volts),
            "Receipt uncertainty differs from calibration declaration.")
    return {
        "clock_uncertainty": declared_clock, "voltage_uncertainties": declared_volts,
        "calibration_sha256": digest(raw), "channel_mapping": mapping,
        "clock_id": d["clock_id"], "calibration_verified": False,
    }
