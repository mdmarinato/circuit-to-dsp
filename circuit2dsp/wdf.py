"""Lower fixed series-parallel networks to an independent C++17 WDF processor."""

from hashlib import sha256

from circuit2dsp.circuit_graph import to_netlist

PORTS = {"r": "ResistorT", "c": "CapacitorT", "l": "InductorT"}


def wdf_namespace(graph):
    # Distinct circuits can share a translation unit for A/B or cascade use.
    key = sha256(to_netlist(graph).encode()).hexdigest()[:16]
    return f"circuit2dsp::wdf_{key}"


class Unsupported(ValueError):
    """The graph cannot be represented by this experimental adapter."""


def wdf_source(graph):
    """Reduce a verified two-terminal graph, retaining an OUT-to-ground probe."""
    lines = []
    branches = {}
    resets = []
    probe = None

    def combine(pair, port):
        if pair in branches:
            name = f"p{len(lines)}"
            lines.append(f"WDFParallelT<double, decltype({branches[pair]}), decltype({port})> "
                         f"{name}{{{branches[pair]}, {port}}};")
            port = name
        branches[pair] = port

    for i, part in enumerate(graph["components"]):
        kind = part["kind"]
        if kind not in PORTS:
            raise Unsupported(f"Only fixed R, L and C are supported. Found {part['id']}.")
        pair = frozenset(pin["node"] for pin in part["pins"])
        if len(pair) != 2:
            raise Unsupported("Each port needs two distinct nodes.")
        # Only generated symbols and numeric values enter C++.
        name = f"b{i}"
        rate = "" if kind == "r" else ", SampleRate"
        if kind != "r":
            resets.append(f"{name}.reset();")
        lines.append(f"{PORTS[kind]}<double> {name}{{{float(part['value'])!r}{rate}}};")
        if pair == {"out", "0"}:
            probe = name
        combine(pair, name)

    terminals = {"in", "0"}
    while len(branches) > 1:
        for node in sorted(set().union(*branches) - terminals):
            edges = [edge for edge in branches if node in edge]
            if len(edges) == 2:
                break
        else:
            raise Unsupported("The graph does not reduce to series and parallel branches.")
        left, right = edges
        name = f"s{len(lines)}"
        a, b = branches.pop(left), branches.pop(right)
        lines.append(f"WDFSeriesT<double, decltype({a}), decltype({b})> {name}{{{a}, {b}}};")
        # The series adaptor reverses polarity. Restore the same reference
        # direction at every level so a grounded leaf measures positive OUT.
        lines.append(f"PolarityInverterT<double, decltype({name})> i{name}{{{name}}};")
        combine(left ^ right, f"i{name}")

    if frozenset(terminals) not in branches or probe is None:
        raise Unsupported("Require an IN-to-ground tree and a branch from OUT to ground.")
    root = branches[frozenset(terminals)]
    setup = "\n    ".join(lines)
    reset = "\n        ".join(resets)
    return f"""#pragma once
// Circuit2DSP WDF export. Keep one instance per channel.
// Requires the chowdsp_wdf single header identified in report.json.
#include <cmath>
#include "chowdsp_wdf.h"

namespace {wdf_namespace(graph)} {{
using namespace chowdsp::wdft;

template <int SampleRate = 48000>
class Circuit final {{
    static_assert(SampleRate == 48000 || SampleRate == 96000 || SampleRate == 192000);
    {setup}
    IdealVoltageSourceT<double, decltype({root})> source{{{root}}};

public:
    Circuit() = default;
    // Ports hold references to other members of this instance.
    Circuit(const Circuit&) = delete;
    Circuit(Circuit&&) = delete;
    Circuit& operator=(const Circuit&) = delete;
    Circuit& operator=(Circuit&&) = delete;

    void reset() noexcept {{
        {reset}
    }}

    double processSample(double x) noexcept {{
        source.setVoltage(x);
        source.incident({root}.reflected());
        {root}.incident(source.reflected());
        return voltage<double>({probe});
    }}
}};
}}
"""
