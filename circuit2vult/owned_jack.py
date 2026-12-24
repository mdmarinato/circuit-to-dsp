"""Opt-in offline numerical probe for one declared capacitive jack contact."""
import argparse
import hashlib
import json
from math import exp, expm1, isfinite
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


def solve(raw, *, c99_rate=None):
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
    if c99_rate is not None:
        return c99_probe(c99_rate, inserted, removed, times, supply, series, closed_ohm, open_ohm,
                         off, on, tau_off, tau_on, hashlib.sha256(raw).hexdigest())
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


def c99_probe(rate, inserted, removed, times, supply, series, closed, opened, off, on,
              tau_off, tau_on, digest):
    if type(rate) is not int or not 48000 <= rate <= 500000:
        raise ValueError("Numeric C99 rate must be an integer from 48000 to 500000.")

    def frame(seconds):
        index = round(seconds * rate)
        if abs(seconds * rate - index) > 1e-9:
            raise ValueError("C99 requires every event and probe on the fixed sample grid; no rounding.")
        return index

    inserted, removed = frame(inserted), frame(removed)
    probes = [frame(t) for t in times]
    if not 0 < inserted < removed or any(a >= b for a, b in zip(probes, probes[1:])):
        raise ValueError("C99 frames must preserve strictly ordered events and probes.")
    values = {"off": off, "on": on, "off_step": -expm1(-1 / (rate * tau_off)),
              "on_step": -expm1(-1 / (rate * tau_on)), "supply": supply, "series": series,
              "open_path": series + opened, "closed_path": series + closed}
    literals = "\n".join(f"static const double {name} = {float(value).hex()};"
                         for name, value in values.items())
    return f"""/* Owned jack, numeric only; declaration SHA-256 {digest}. */
#include <stddef.h>
#include <stdio.h>
#include <string.h>

{literals}
static const unsigned long probes[] = {{ {", ".join(map(str, probes))} }};
static const unsigned long insertion = {inserted};
static const unsigned long removal = {removed};
static const double rate = {rate}.0;

static void run(void) {{
    double tip = off; /* Reset to the declared removed DC state each run. */
    unsigned long tick;
    size_t next = 0;
    for (tick = 0; next < sizeof(probes) / sizeof(probes[0]); ++tick) {{
        int closed = tick >= insertion && tick < removal;
        if (tick == probes[next]) {{
            double current = (supply - tip) / (closed ? closed_path : open_path);
            printf("%.17g,%d,%.17g,%.17g,%.17g\\n",
                   tick / rate, closed, tip, supply - current * series, current);
            ++next;
        }}
        /* At the edge report the new contact with continuous tip voltage,
           then advance the capacitor over this interval under the new state. */
        tip += ((closed ? on : off) - tip) * (closed ? on_step : off_step);
    }}
}}

int main(int argc, char **argv) {{
    if (argc != 1 && (argc != 2 || strcmp(argv[1], "--repeat") != 0)) return 2;
    run();
    if (argc == 2) run();
    return ferror(stdout) ? 1 : 0;
}}
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("declaration", type=Path)
    parser.add_argument("--c99-rate", type=int, metavar="HZ",
                        help="emit numeric C99 instead of JSON; exact grid only")
    args = parser.parse_args()
    try:
        with args.declaration.open("rb") as handle:
            value = solve(handle.read(65537), c99_rate=args.c99_rate)
    except (OSError, ValueError, RecursionError) as exc:
        parser.error(str(exc))
    if args.c99_rate is None:
        print(json.dumps(value, allow_nan=False))
    else:
        print(value, end="")


if __name__ == "__main__":
    main()
