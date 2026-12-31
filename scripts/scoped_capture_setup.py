"""Bind v2 predeclared fixture/setup and actual observation labels, not hardware proof."""
from decimal import Decimal
import json

from scripts.check_daw_session_evidence import keys, no_duplicate_keys, nonempty, require
from scripts.check_physical_capture_evidence import instant
from scripts.scoped_capture_native import digest
from scripts.scoped_capture_plan import PLAN_BYTES


def bind_setup(raw, plan, receipt, pair):
    """The operator's declared setup is frozen, not inferred or independently verified."""
    require(plan.version == 2 and plan.frozen_artifacts is not None, "Require v2 frozen setup plan.")
    require(isinstance(raw, bytes) and 0 < len(raw) <= PLAN_BYTES,
            "Require bounded setup declaration.")
    frozen = plan.frozen_artifacts
    limits, calibration, as_built, protocol = (receipt[k] for k in
        ("predeclared_limits", "calibration", "as_built", "protocol"))
    require(frozen["as_built_sha256"] == as_built["record"]["sha256"] and
            frozen["calibration_sha256"] == calibration["record"]["sha256"] and
            frozen["setup_sha256"] == protocol["procedure"]["sha256"] == digest(raw),
            "Frozen setup, calibration or as-built artifact differs.")
    require(limits["frozen_utc"] == plan.frozen_utc, "Receipt freeze time differs from hashed plan.")
    freeze = instant(plan.frozen_utc, "capture plan freeze time")
    require(instant(calibration["performed_utc"], "calibration time") <= freeze,
            "Calibration postdates the frozen setup plan.")
    require(freeze < instant(pair["captured_utc"], "capture UTC"), "Capture predates frozen setup plan.")
    d = json.loads(raw, object_pairs_hook=no_duplicate_keys, parse_float=Decimal)
    keys(d, {"version", "kind", "recorded_utc", "model_sha256", "as_built_revision",
             "unit_id", "as_built_sha256", "conditions", "stimulus", "load", "controls", "routing",
             "measurement_points", "actual_source_load_basis", "model_boundary_deviations"}, "setup declaration")
    require(type(d["version"]) is int and d["version"] == 1 and
            d["kind"] == "scoped_" + plan.model.slug + "_setup_declaration",
            "Unexpected setup schema or kind.")
    require(instant(d["recorded_utc"], "setup declaration time") <= freeze, "Setup postdates its freeze.")
    require(d["model_sha256"] == plan.model_sha256 and d["as_built_sha256"] == frozen["as_built_sha256"],
            "Setup model or as-built artifact differs.")
    require(nonempty(d, "as_built_revision") == nonempty(as_built, "revision") and
            nonempty(d, "unit_id") == nonempty(as_built, "unit_id") and
            nonempty(d, "conditions") == nonempty(pair, "conditions"),
            "Setup as-built identity or held-out conditions differ.")
    for key in ("stimulus", "load", "controls", "routing"):
        require(nonempty(d, key) == nonempty(protocol, key), "Setup protocol declaration differs.")
    nonempty(d, "actual_source_load_basis")
    nonempty(d, "model_boundary_deviations")
    lanes = set(plan.model.input_channels + plan.model.output_channels)
    points = d["measurement_points"]
    require(isinstance(points, dict) and set(points) == lanes, "Require all named physical measurement points.")
    labels = [nonempty(points, lane) for lane in lanes]
    require(len({label.strip().casefold() for label in labels}) == len(labels),
            "Physical measurement point labels must be distinct.")
    return {"setup_sha256": frozen["setup_sha256"], "as_built_sha256": frozen["as_built_sha256"],
            "calibration_sha256": frozen["calibration_sha256"],
            "frozen_utc": plan.frozen_utc, "setup_metadata_bound": True, "setup_verified": False}
