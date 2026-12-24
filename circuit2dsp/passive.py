"""Generate a fixed 48 kHz trapezoidal model from passive branch incidence."""

import numpy as np

from circuit2dsp.diodes import diode_lines, diode_port, ladder_lines


def _resistive_t_feedback(parts, nodes, out, minus, plus):
    """Accept only an inverting, explicitly loaded five-resistor T network."""
    if (out != "out" or plus != "0" or minus in {"in", "out", "0"} or
            len(parts) != 5 or len(nodes) != 3 or
            any(p["kind"] != "r" or not np.isfinite(p["value"]) or p["value"] <= 0 for p in parts)):
        return False
    center = set(nodes) - {out, minus}
    if len(center) != 1 or minus not in nodes:
        return False
    tee, = center
    expected = {
        frozenset(("in", minus)), frozenset((out, tee)),
        frozenset((tee, minus)), frozenset((tee, "0")), frozenset((out, "0")),
    }
    # Matching five roles against five branches excludes parallel duplicates.
    return {frozenset(pin["node"] for pin in part["pins"]) for part in parts} == expected


def passive_source(graph, *, opamp=None):
    parts = [p for p in graph["components"] if p["kind"] != "o"]
    amplifiers = [p for p in graph["components"] if p["kind"] == "o"]
    nodes = sorted(set(graph["nodes"]) - {"in", "0"})
    if len(graph["components"]) > 32 or len(nodes) > 12:
        raise ValueError("Passive export supports at most 32 parts and 12 unknown voltages.")
    if not {"in", "out", "0"} <= set(graph["nodes"]):
        raise ValueError("Connect IN, OUT and ground.")
    port = diode_port(parts)
    names = ["in", *nodes, "0"]
    incidence = np.zeros((len(names), len(parts)))
    edges = {name: [] for name in names}
    conductance, dynamic, signs = [], [], []
    for j, part in enumerate(parts):
        a, b = (pin["node"] for pin in part["pins"])
        edges[a].append(b)
        edges[b].append(a)
        incidence[names.index(a), j] = 1
        incidence[names.index(b), j] = -1
        kind, value = part["kind"], part["value"]
        if kind == "r":
            conductance.append(1 / value)
        elif kind == "d":
            conductance.append(0.0)
        elif kind in ("c", "l"):
            dynamic.append(j)
            signs.append(-1 if kind == "c" else 1)
            conductance.append(96000 * value if kind == "c" else 1 / value / 96000)
        else:
            raise ValueError("Only fixed R, L and C branches are supported.")
    constraints = {}
    for op in amplifiers:
        out, minus, plus = (p["node"] for p in op["pins"])
        if (out not in nodes or out in constraints or plus in (out, minus)
                or minus in ("in","0")
                or (minus != out and not any(
                    p["kind"] == "r" and {pin["node"] for pin in p["pins"]} == {out,minus}
                    for p in parts) and not (
                        len(amplifiers) == 1 and _resistive_t_feedback(parts, nodes, out, minus, plus)))):
            raise ValueError("Use a distinct output and direct or resistive negative feedback.")
        constraints[out] = (minus,plus)
        for terminal in (minus,plus):
            edges[out].append(terminal)
            edges[terminal].append(out)
    seen, pending = set(), ["in"]
    while pending:
        name = pending.pop()
        if name not in seen:
            seen.add(name)
            if name != "0":
                pending.extend(edges[name])
    if seen != set(names) or any(len(edges[name]) < 2 for name in nodes):
        raise ValueError("Remove isolated branches and open terminals before export.")
    poles = list(constraints) if opamp else []
    if opamp and (not poles or port):
        raise ValueError("A finite amplifier requires a linear negative-feedback network.")
    if len(dynamic) + len(poles) > 12:
        raise ValueError("Passive export supports at most 12 reactive branches.")

    # Each branch current is g*(v + history). Solve once for the response
    # of all node voltages to [input, history_0, ..., history_n].
    b = incidence[1:-1]
    drive = np.column_stack((incidence[0], np.eye(len(parts))[:, dynamic]))
    with np.errstate(over="raise", invalid="raise", divide="raise"):
        try:
            weighted = b * conductance
            matrix = weighted @ b.T
            rhs = -weighted @ drive
            if poles:
                rhs = np.pad(rhs, ((0, 0), (0, len(poles))))
            # Ideal amplifier output current is unconstrained. Replace its KCL
            # row by the virtual short Vminus = Vplus, including a driven input.
            for out,(minus,plus) in constraints.items():
                row = nodes.index(out)
                matrix[row] = 0
                rhs[row] = 0
                for node, sign in ((minus, 1), (plus, -1)):
                    if node == "in":
                        rhs[row,0] -= sign
                    elif node != "0":
                        matrix[row,nodes.index(node)] += sign
                if opamp:
                    # (1 + s*tau) Vout = A0 (Vplus - Vminus).
                    # The trapezoidal derivative uses a signed voltage history.
                    alpha = 96000 / (2 * np.pi * opamp.gbw_hz)
                    matrix[row, row] += 1 / opamp.gain + alpha
                    rhs[row, 1 + len(dynamic) + poles.index(out)] = -alpha
            if not np.isfinite(matrix).all() or np.linalg.cond(matrix) > 1e10:
                raise ValueError("The passive network is ill-conditioned.")
            volts = np.linalg.solve(matrix, rhs)
            drops = (b.T @ volts)[dynamic]
            drops[:, 0] += incidence[0, dynamic]
            if poles:
                drops = np.vstack((drops, [volts[nodes.index(out)] for out in poles]))
                signs.extend([-1] * len(poles))
            # The voltage drops already include the input terminal. Only the
            # previous branch histories are added in h' = +/- (2 * v + h).
            update = 2 * drops
            update[:, 1:] += np.eye(len(signs))
            update *= np.asarray(signs)[:, None]
            if not np.isfinite(volts).all() or not np.isfinite(update).all():
                raise ValueError("Nonfinite network coefficients.")
            if signs and max(abs(np.linalg.eigvals(update[:, 1:]))) >= 1 - 1e-10:
                raise ValueError("The network has an undamped or redundant state.")
        except (FloatingPointError, np.linalg.LinAlgError) as exc:
            raise ValueError("Cannot solve the passive network reliably.") from exc

    states = [f"hist_{i}" for i in range(len(signs))]

    def expression(row):
        # Omit exact zeros only. Small coefficients may carry a genuine feedback path.
        return " + ".join(f"({w:.16e}) * {name}" for w, name in zip(row, ["x", *states]) if w) or "0.0"

    if isinstance(port, dict):
        if constraints:
            raise ValueError("Diode ladders require passive branches.")
        lines = ladder_lines(port, nodes, matrix, rhs, states, incidence[0, dynamic], expression)
    elif port:
        lines = diode_lines(port, incidence, matrix, volts, nodes.index("out"), states, dynamic, update, expression)
    else:
        label = "Ideal feedback network" if constraints else "Passive network"
        if opamp:
            label = f"Single-pole feedback, A0={opamp.gain:g} V/V, GBW={opamp.gbw_hz:g} Hz"
        lines = [f"// {label}, trapezoidal integration at 48000 Hz.",
                 "fun filter_sample(x:real, setting:real) : real {"]
        lines.extend(f"  mem {state};" for state in states)
        lines.append(f"  val y = {expression(volts[nodes.index('out')])};")
        # A grounded output branch has an already solved drop of +/- y.
        # Share it across all such branches, retaining the old state until
        # every next value is ready. Floating branches keep the matrix row.
        grounded = {i: incidence[names.index("out"), j] for i, j in enumerate(dynamic)
                    if incidence[names.index("out"), j] and incidence[-1, j]}
        if "out" in poles:
            grounded[len(dynamic) + poles.index("out")] = 1
        if grounded:
            lines.append("  val twice_out = 2.0 * y;")
        for i, row in enumerate(update):
            if i in grounded:
                history = states[i] if signs[i] > 0 else "-" + states[i]
                op = "+" if signs[i] * grounded[i] > 0 else "-"
                value = f"{history} {op} twice_out"
            else:
                value = expression(row)
            lines.append(f"  val next_{i} = {value};")
        lines.extend(f"  {state} = next_{i};" for i, state in enumerate(states))
        lines.append("  return y;")
    return "\n".join([*lines, "}",
                      "fun process(x:real) : real { return filter_sample(x, 1.0); }",
                      "fun noteOn(note:int, velocity:int, channel:int) {}",
                      "fun noteOff(note:int, channel:int) {}",
                      "fun controlChange(control:int, value:int, channel:int) {}", ""])
