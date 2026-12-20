"""Turn a checked passive graph into a self-contained C++17 wave filter."""

from dataclasses import dataclass
from hashlib import sha256

from circuit2dsp.circuit_graph import to_netlist


class Unsupported(ValueError):
    """The graph needs a different topology or device model."""


class NeedsMatrix(Unsupported):
    """A two-terminal reduction cannot preserve the requested probe."""


@dataclass
class Tree:
    ports: list[tuple[str, float]]
    joins: list[tuple[str, int, int]]
    probe: int

    @property
    def root(self):
        return len(self.ports) + len(self.joins) - 1


def reduce_graph(graph):
    """Fold parallel edges first, then eliminate degree-two internal nodes."""
    ports = []
    joins = []
    branches = {}
    probe = None
    for part in graph["components"]:
        if part["kind"] not in {"r", "c", "l"}:
            raise Unsupported(f"Only fixed R, L and C are supported. Found {part['id']}.")
        ports.append((part["kind"], float(part["value"])))

    def join(kind, left, right):
        joins.append((kind, left, right))
        return len(ports) + len(joins) - 1

    def add(pair, port):
        if pair in branches:
            port = join("parallel", branches[pair], port)
        branches[pair] = port

    for i, part in enumerate(graph["components"]):
        pair = frozenset(pin["node"] for pin in part["pins"])
        if len(pair) != 2:
            raise Unsupported("Each port needs two distinct nodes.")
        if pair == {"out", "0"}:
            probe = i
        add(pair, i)

    terminals = {"in", "0"}
    while len(branches) > 1:
        for node in sorted(set().union(*branches) - terminals):
            edges = [edge for edge in branches if node in edge]
            if len(edges) == 2:
                break
        else:
            raise NeedsMatrix("The graph does not reduce to series and parallel branches.")
        left, right = edges
        add(left ^ right, join("series", branches.pop(left), branches.pop(right)))

    if frozenset(terminals) not in branches or probe is None:
        raise NeedsMatrix("Require an IN-to-ground tree and a branch from OUT to ground.")
    return Tree(ports, joins, probe)


def wdf_namespace(graph):
    # Distinct circuits can share a translation unit for A/B or cascade use.
    key = sha256(to_netlist(graph).encode()).hexdigest()[:16]
    return f"circuit2dsp::wdf_{key}"


def wdf_source(tree, namespace):
    """Emit adapted voltage waves. Only generated indices and numeric values enter C++."""
    members, up, down, stores = [], [], [], []
    for i, (kind, value) in enumerate(tree.ports):
        impedance = {"r": repr(value), "c": f"1.0 / (2.0 * SampleRate * {value!r})",
                     "l": f"2.0 * SampleRate * {value!r}"}[kind]
        members.append(f"static constexpr double z{i} = {impedance};")
        if kind == "r":
            up.append(f"constexpr double b{i} = 0.0;")
        else:
            members.append(f"double state{i} = 0.0;")
            up.append(f"const double b{i} = state{i};")
            sign = "-" if kind == "l" else ""
            stores.append(f"state{i} = {sign}a{i};")

    # At a series junction the current is shared, at a parallel junction
    # the voltage is shared. Compute all old reflections before any writes.
    for k, (kind, i, j) in enumerate(tree.joins, start=len(tree.ports)):
        if kind == "series":
            z = f"z{i} + z{j}"
            b = f"b{i} + b{j}"
            first = f"b{i} + (z{i} / z{k}) * (a{k} - b{k})"
            second = f"a{k} - a{i}"
        else:
            z = f"z{i} * z{j} / (z{i} + z{j})"
            b = f"(z{j} * b{i} + z{i} * b{j}) / (z{i} + z{j})"
            first = f"a{k} + b{k} - b{i}"
            second = f"a{k} + b{k} - b{j}"
        members.append(f"static constexpr double z{k} = {z};")
        up.append(f"const double b{k} = {b};")
        down.append(f"[[maybe_unused]] const double a{j} = {second};")
        down.append(f"[[maybe_unused]] const double a{i} = {first};")

    setup = "\n    ".join(members)
    root = f"const double a{tree.root} = 2.0 * x - b{tree.root};"
    steps = "\n        ".join([*up, root, *reversed(down), *stores])
    return processor(namespace, setup, steps + f"\n        return 0.5 * (a{tree.probe} + b{tree.probe});")


OVERSAMPLE = 8
LATENCY = 64  # Total FIR group delay in 48 kHz host frames.


def lowpass():
    """Unity DC, 24 kHz cutoff midway between 20 kHz audio and its first image."""
    import numpy as np

    span = LATENCY * OVERSAMPLE
    t = np.arange(span + 1) - span // 2
    h = np.sinc(t / OVERSAMPLE) * np.kaiser(span + 1, 11.0)
    h[(t != 0) & (t % OVERSAMPLE == 0)] = 0
    return h / h.sum()


def oversampled():
    # Polyphase interpolation visits only nonzero input positions. At the
    # output, compute just the decimated sample at phase zero of each block.
    h = lowpass().tolist()
    taps = ",\n        ".join(", ".join(map(repr, h[n:n+8])) for n in range(0, len(h), 8))
    return f"""// 48 kHz host input and output. Align dry paths by latencyFrames.
class Oversampled48 final {{
    static constexpr int factor = {OVERSAMPLE};
    static constexpr int length = {len(h)};
    static constexpr double taps[length] = {{
        {taps}
    }};
    Circuit<48000 * factor> core;
    static constexpr int frames = {LATENCY+1};
    double input[frames]{{}}, filtered[frames][factor]{{}};
    int head = 0;

public:
    static constexpr int latencyFrames = {LATENCY};
    void reset() noexcept {{ *this = Oversampled48{{}}; }}

    double processSample(double x) noexcept {{
        // The center is the only nonzero tap of phase zero. All other
        // decimation phases read completed frames, including after wrap.
        input[head] = x;
        const int center = (head + frames - latencyFrames / 2) % frames;
        double up[factor]{{}}, down[factor]{{}};
        up[0] = taps[length / 2] * input[center];
        down[0] = taps[length / 2] * filtered[center][0];
        int frame = head;
        for (int k = 0; k < latencyFrames; ++k) {{
            const double sample = input[frame];
            if (--frame < 0) frame = frames - 1;
            for (int p = 1; p < factor; ++p) {{
                const double weight = taps[k * factor + p];
                up[p] += weight * sample;
                down[p] += weight * filtered[frame][factor - p];
            }}
        }}
        double y = 0.0;
        for (int p = 0; p < factor; ++p) {{
            filtered[head][p] = core.processSample(factor * up[p]);
            y += down[p];
        }}
        if (++head == frames) head = 0;
        return y;
    }}
}};"""


def processor(namespace, setup, steps):
    return f"""#pragma once
// Circuit2DSP wave digital filter. Use one instance per channel.
namespace {namespace} {{
template <int SampleRate = 48000>
class Circuit final {{
    static_assert(SampleRate == 48000 || SampleRate == 96000 || SampleRate == 192000 || SampleRate == 384000);
    {setup}

public:
    void reset() noexcept {{ *this = Circuit{{}}; }}

    double processSample(double x) noexcept {{
        {steps}
    }}
}};

{oversampled()}
}}
"""


def rigid_source(graph, namespace, rates):
    """Solve one linear multiport per rate and emit only its probe and state rows."""
    import numpy as np

    parts = graph["components"]
    nodes = sorted(set(graph["nodes"]) - {"in", "0"})
    dynamic = [i for i, p in enumerate(parts) if p["kind"] in ("c", "l")]
    if not dynamic or any(p["kind"] not in {"r", "c", "l"} for p in parts):
        raise Unsupported("The linear multiport requires fixed RLC components.")
    incidence = np.zeros((len(nodes) + 2, len(parts)))
    labels = ["in", *nodes, "0"]
    for i, part in enumerate(parts):
        for sign, pin in zip((1, -1), part["pins"], strict=True):
            incidence[labels.index(pin["node"]), i] += sign

    # B maps port currents to internal nodes. Each reactive port presents
    # the previous reflected wave behind its matched resistance.
    B = incidence[1:-1]
    drive = np.column_stack((-incidence[0], np.eye(len(parts))[:, dynamic]))
    inputs = ["x", *(f"b{i}" for i in dynamic)]

    def dot(row):
        return " + ".join(f"({v!r} * {name})" for v, name in zip(row.tolist(), inputs) if v) or "0.0"

    blocks = []
    for rate in rates:
        conductance = []
        for part in parts:
            v = part["value"]
            conductance.append({"r": 1 / v, "c": 2 * rate * v, "l": 1 / (2 * rate * v)}[part["kind"]])
        weighted = B * conductance
        matrix = weighted @ B.T
        if not np.isfinite(matrix).all() or np.linalg.cond(matrix) > 1e10:
            raise Unsupported("The linear multiport is ill-conditioned.")
        volts = np.linalg.solve(matrix, weighted @ drive)
        # a = 2V - b, then the inductor reflects with a negative sign.
        incident = 2 * (B[:, dynamic].T @ volts)
        incident[:, 0] += 2 * incidence[0, dynamic]
        incident[:, 1:] -= np.eye(len(dynamic))
        if not np.isfinite(incident).all() or not np.isfinite(volts).all():
            raise Unsupported("The scattering matrix contains nonfinite coefficients.")
        lines = [f"const double y = {dot(volts[nodes.index('out')])};"]
        for i, row in zip(dynamic, incident):
            lines.append(f"const double a{i} = {dot(row)};")
        for i in dynamic:
            sign = "-" if parts[i]["kind"] == "l" else ""
            lines.append(f"b{i} = {sign}a{i};")
        lines.append("return y;")
        body = "\n            ".join(lines)
        blocks.append(f"if constexpr (SampleRate == {rate}) {{\n            {body}\n        }}")
    members = "\n    ".join(f"double b{i} = 0.0;" for i in dynamic)
    return processor(namespace, members, " else ".join(blocks))
