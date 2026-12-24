"""Opt-in offline numerical probe for one declared capacitive jack contact."""
import argparse
import hashlib
import json
from math import exp, isfinite
from pathlib import Path


def object_of(value, *names):
    if type(value) is not dict or set(value) != set(names):
        raise ValueError("Expected exactly: " + ", ".join(names))
    return value


def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON field: {key}")
        result[key] = value
    return result


def number(value, low, high):
    if type(value) not in (int, float) or not low <= value <= high or not isfinite(value):
        raise ValueError(f"Expected a finite number in [{low}, {high}].")
    return value


def solve(raw):
    if len(raw) > 65536:
        raise ValueError("Probe exceeds 64 KiB.")
    cfg = object_of(json.loads(raw, object_pairs_hook=unique_pairs), "schema", "terminals",
                    "states", "circuit", "events", "times_s")
    if cfg["schema"] != "owned-jack-1":
        raise ValueError("Expected owned-jack-1.")
    terminals = object_of(cfg["terminals"], "source", "common", "tip", "return")
    names = list(terminals.values())
    if any(type(name) is not str or not name.isascii() or not name.isidentifier()
           or len(name) > 32 for name in names) or len({name.casefold() for name in names}) != 4:
        raise ValueError("Require four distinct ASCII terminal identifiers.")
    states = object_of(cfg["states"], "removed", "inserted")
    for state in states.values():
        object_of(state, "from", "to", "closed")
    for name, closed in (("removed", False), ("inserted", True)):
        if states[name] != {"from": terminals["common"], "to": terminals["tip"], "closed": closed} or (
                type(states[name]["closed"]) is not bool):
            raise ValueError("Declare the common-to-tip contact open when removed, closed when inserted.")
    circuit = object_of(cfg["circuit"], "source_v", "series_ohm", "load_ohm", "load_f",
                        "closed_ohm", "open_ohm")
    supply = number(circuit["source_v"], 0.1, 10)
    series = number(circuit["series_ohm"], 1, 1e6)
    load = number(circuit["load_ohm"], 100, 1e7)
    capacitance = number(circuit["load_f"], 1e-12, 1e-2)
    closed_ohm = number(circuit["closed_ohm"], 1e-6, 100)
    open_ohm = number(circuit["open_ohm"], 1e6, 1e12)

    events = cfg["events"]
    if type(events) is not list or len(events) != 2:
        raise ValueError("Declare exactly one insertion followed by one removal.")
    for event in events:
        object_of(event, "time_s", "state")
    if [item["state"] for item in events] != ["inserted", "removed"]:
        raise ValueError("Declare insertion before removal.")
    inserted, removed = [number(item["time_s"], 1e-9, 10) for item in events]
    if inserted >= removed:
        raise ValueError("Contact event times must be strictly increasing.")
    times = cfg["times_s"]
    if type(times) is not list or not 1 <= len(times) <= 1024:
        raise ValueError("Declare 1 to 1024 ordered sample times.")
    times = [number(t, 0, 10) for t in times]
    if any(a >= b for a, b in zip(times, times[1:])):
        raise ValueError("Sample times must be strictly increasing.")

    def limits(contact):
        branch = series + contact
        return supply * load / (load + branch), capacitance / (1 / branch + 1 / load)

    off, tau_off = limits(open_ohm)
    on, tau_on = limits(closed_ohm)
    at_removal = on + (off - on) * exp(-(removed - inserted) / tau_on)
    rows = []
    for t in times:
        if t < inserted:
            tip, state, contact = off, "removed", open_ohm
        elif t < removed:
            tip = on + (off - on) * exp(-(t - inserted) / tau_on)
            state, contact = "inserted", closed_ohm
        else:
            tip = off + (at_removal - off) * exp(-(t - removed) / tau_off)
            state, contact = "removed", open_ohm
        current = (supply - tip) / (series + contact)
        rows.append({"time_s": t, "declared_state": state, "tip_v": tip,
                     "common_v": supply - current * series, "contact_current_a": current})
    return {"scope": "owned_jack_offline_numeric_only", "source_sha256": hashlib.sha256(raw).hexdigest(),
            "terminals": terminals, "declared_events": events, "initial_condition": "removed_dc_equilibrium",
            "samples": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("declaration", type=Path)
    args = parser.parse_args()
    try:
        with args.declaration.open("rb") as handle:
            value = solve(handle.read(65537))
    except (OSError, ValueError, RecursionError) as exc:
        parser.error(str(exc))
    print(json.dumps(value, allow_nan=False))


if __name__ == "__main__":
    main()
