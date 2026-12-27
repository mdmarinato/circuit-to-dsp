"""Offline inspection of an explicitly typed two-stage CMOS startup fixture."""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import sys

SCHEMA = "c2d.cmos_startup_topology.v1"
MAX_BYTES = 12288
TOP = {"schema", "supply_v", "output", "startup", "passives", "mos"}
TERMINALS = {
    "P1": dict(d="STAGE1", g="INPUT", s="VDD", b="VDD"),
    "N1": dict(d="STAGE1", g="INPUT", s="0", b="0"),
    "P2": dict(d="OUT", g="STAGE1", s="VDD", b="VDD"),
    "N2": dict(d="OUT", g="STAGE1", s="0", b="0"),
}
BRANCHES = {"R1": ("STAGE1", "TIMING"), "R2": ("INPUT", "TIMING"),
            "C1": ("OUT", "TIMING")}
MOS_FIELDS = {"level", "type", "pins", "geometry_si", "parameters_si"}
GEOMETRY = {"W", "L", "AD", "AS", "PD", "PS"}
PARAMETERS = {"VTO", "KP", "GAMMA", "PHI", "LAMBDA", "RD", "RS", "IS",
              "PB", "MJ", "CBD", "CBS", "CGSO", "CGDO", "CGBO", "TNOM_C"}
DYNAMIC = {"RD", "RS", "IS", "CBD", "CBS", "CGSO", "CGDO", "CGBO"}


def _unique_fields(fields):
    obj = {}
    for key, value in fields:
        if key in obj:
            raise ValueError("Duplicate JSON field.")
        obj[key] = value
    return obj


def _nonstandard_number(_value):
    raise ValueError("Non-standard JSON number.")


def _number(value, lo, hi):
    return type(value) in (float, int) and lo <= value <= hi and math.isfinite(value)


def inspect_startup_fixture(raw: bytes) -> dict:
    """Preserve declared evidence and produce blockers, never compiled code."""
    if not 0 < len(raw) <= MAX_BYTES or not raw.isascii():
        raise ValueError("Expected a small ASCII typed CMOS fixture.")
    try:
        obj = json.loads(raw, object_pairs_hook=_unique_fields, parse_constant=_nonstandard_number)
    except (ValueError, RecursionError):
        raise ValueError("Expected unambiguous bounded JSON.") from None
    if not isinstance(obj, dict) or obj.get("schema") != SCHEMA or obj.keys() != TOP:
        raise ValueError("Expected the complete explicit CMOS startup topology schema.")

    results = []
    if obj["output"] != {"node": "OUT", "return": "0", "external_load": "none"}:
        results.append({"code": "unsupported_output", "path": "output"})
    if not _number(obj["supply_v"], 1., 15.):
        results.append({"code": "unsupported_supply", "path": "supply_v"})
    if obj["startup"] not in (
            {"mode": "zero_charge_no_operating_point", "source_mode": "declared_dc"},
            {"mode": "operating_point", "source_mode": "declared_dc"}):
        results.append({"code": "unsupported_initial_state", "path": "startup",
                        "accepted_modes": ["zero_charge_no_operating_point", "operating_point"]})
    passives = obj["passives"]
    if not isinstance(passives, dict) or passives.keys() != BRANCHES.keys():
        results.append({"code": "unsupported_passive_mapping", "path": "passives"})
    else:
        for ref, (a, b) in BRANCHES.items():
            record = passives[ref]
            lo, hi = (1e-13, 1e-4) if ref == "C1" else (1., 1e8)
            if (not isinstance(record, dict) or record.keys() != {"pins", "value_si"}
                    or record["pins"] not in ([a, b], [b, a])
                    or not _number(record["value_si"], lo, hi)):
                results.append({"code": "unsupported_passive_mapping", "path": f"passives.{ref}"})
    evidence = {}
    mos = obj["mos"]
    if not isinstance(mos, dict) or mos.keys() != TERMINALS.keys():
        results.append({"code": "unsupported_mos_inventory", "path": "mos"})
    else:
        for ref, pins in TERMINALS.items():
            path = f"mos.{ref}"
            part = mos[ref]
            if not isinstance(part, dict) or part.keys() != MOS_FIELDS:
                results.append({"code": "incomplete_mos_declaration", "path": path})
                continue
            if part["pins"] != pins:
                results.append({"code": "unsupported_terminal_mapping", "path": path + ".pins",
                                "expected": pins})
            typ = "PMOS" if ref.startswith("P") else "NMOS"
            if type(part["level"]) is not int or part["level"] != 1 or part["type"] != typ:
                results.append({"code": "unsupported_mos_model", "path": path})
            geom, params = part["geometry_si"], part["parameters_si"]
            if (not isinstance(geom, dict) or geom.keys() != GEOMETRY
                    or not all(_number(value, 1e-8 if key in {"W", "L"} else 0., 1e-2)
                               for key, value in geom.items())):
                results.append({"code": "unresolved_geometry", "path": path + ".geometry_si"})
            if not isinstance(params, dict):
                results.append({"code": "unresolved_parameters", "path": path + ".parameters_si",
                                "missing": sorted(PARAMETERS)})
                continue
            missing = PARAMETERS - params.keys()
            extra = params.keys() - PARAMETERS
            lo_v, hi_v = (-15., -.01) if typ == "PMOS" else (.01, 15.)
            limits = {"VTO": (lo_v, hi_v), "KP": (1e-12, 1.),
                      "PHI": (.01, 5.), "PB": (.01, 5.), "MJ": (0., .99),
                      "TNOM_C": (-50., 150.)}
            invalid = [key for key in PARAMETERS & params.keys()
                       if not _number(params[key], *limits.get(key, (0., 1e6)))]
            if missing or extra or invalid:
                results.append({"code": "unresolved_parameters", "path": path + ".parameters_si",
                                "missing": sorted(missing), "extra": sorted(extra),
                                "invalid": sorted(invalid)})
            present = [key for key in sorted(DYNAMIC)
                       if key in params and _number(params[key], 0., 1e6) and params[key] != 0]
            if present:
                results.append({"code": "unsupported_device_parasitics", "path": path + ".parameters_si",
                                "declared_nonzero": present})
            if not any(item["path"].startswith(path) and item["code"] != "unsupported_device_parasitics"
                       for item in results):
                evidence[ref] = {"type": typ, "level": 1, "pins": pins,
                                 "geometry_si": geom, "parameters_si": params,
                                 "provenance": "declared_by_typed_fixture"}

    topology_issues = {"unsupported_output", "unsupported_supply", "unsupported_passive_mapping",
                       "unsupported_mos_inventory", "incomplete_mos_declaration",
                       "unsupported_terminal_mapping", "unsupported_mos_model"}
    topology_matches = not any(item["code"] in topology_issues for item in results)
    results.append({"code": "two_stage_startup_solver_not_qualified", "path": "startup"})
    return {"schema": SCHEMA, "input_sha256": sha256(raw).hexdigest(),
            "status": "inspection_only", "export_ready": False,
            "topology_matches": topology_matches, "mos_evidence": evidence,
            "network": {k: obj[k] for k in ("supply_v", "output", "passives")} if topology_matches else None,
            "startup": obj["startup"] if not any(
                r["code"] == "unsupported_initial_state" for r in results) else None,
            "diagnostics": results}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixture", type=Path, help="Explicit locally authored JSON, not a SPICE netlist.")
    args = parser.parse_args(argv)
    try:
        with args.fixture.open("rb") as fixture:
            report = inspect_startup_fixture(fixture.read(MAX_BYTES + 1))
    except (ValueError, OSError) as exc:
        print(f"CMOS inspection refused: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(report, sort_keys=True, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
