"""Offline trapezoidal R/C and static Shockley solver for a checked graph."""

import numpy as np

from circuit2dsp.diodes import MODELS, THERMAL_V


class ConvergenceError(ValueError):
    """The attempted sample did not change the accepted circuit state."""


def _partition(graph):
    """Keep every unknown diode terminal. Eliminate the other nodes together."""
    parts = graph["components"]
    nodes = set(graph["nodes"])
    if not {"in", "0", "out"} <= nodes:
        raise ValueError("Connect IN, OUT and ground.")
    if len(parts) > 32 or len(nodes) > 14:
        raise ValueError("Use at most 32 parts and 12 unknown voltages.")
    adjacent = {node: [] for node in nodes}
    terminals = set()
    ports = {}
    for part in parts:
        kind = part["kind"]
        if kind not in {"r", "c", "d"}:
            raise ValueError("Use fixed resistors, capacitors and static diodes.")
        a, b = (pin["node"] for pin in part["pins"])
        adjacent[a].append(b)
        adjacent[b].append(a)
        if kind == "d":
            if part["literal"] not in MODELS:
                raise ValueError(f"Unsupported diode model {part['literal']}.")
            if {a, b} == {"0", "in"}:
                raise ValueError("A junction across the ideal source has no unknown terminal.")
            ports.setdefault(tuple(sorted((a, b))), []).append(part["id"])
            terminals.update((a, b))
    if not ports:
        raise ValueError("The coupled solver requires at least one diode.")
    seen, pending = set(), ["in"]
    while pending:
        node = pending.pop()
        if node not in seen:
            seen.add(node)
            if node != "0":
                pending.extend(adjacent[node])
    unknown = nodes - {"0", "in"}
    if seen != nodes or any(len(adjacent[node]) < 2 for node in unknown):
        raise ValueError("Remove isolated branches and open terminals.")
    return sorted(unknown & terminals), sorted(unknown - terminals), ports


class CoupledSolver:
    """Eliminate the passive interior once, then solve all junctions jointly.

    Set sample_rate to None for DC operating points with all capacitors open.
    IN is a prescribed voltage. Every probe is relative to ground.
    """

    def __init__(self, graph, sample_rate=48000):
        active, interior, self.ports = _partition(graph)
        self.nodes = active + interior
        self.active = active
        self.interior = interior
        if sample_rate is not None and sample_rate not in (48000, 96000, 192000):
            raise ValueError("Use 48, 96 or 192 kHz.")
        fs = sample_rate or 0
        parts = graph["components"]
        incidence = np.zeros((len(self.nodes) + 2, len(parts)))
        names = [*self.nodes, "in", "0"]
        caps, diodes = [], []
        g = np.zeros(len(parts))
        for j, part in enumerate(parts):
            for pin, sign in zip(part["pins"], (1, -1)):
                incidence[names.index(pin["node"]), j] = sign
            if part["kind"] == "r":
                g[j] = 1 / part["value"]
            elif part["kind"] == "c" and fs:
                caps.append(j)
                g[j] = 2 * fs * part["value"]
            elif part["kind"] == "d":
                diodes.append(j)
        k = len(active)
        self.isat, emission = np.array([MODELS[parts[j]["literal"]] for j in diodes]).T
        self.scale = 1 / (THERMAL_V * emission)
        self.d = incidence[:k, diodes]
        self.input_d = incidence[-2, diodes]
        self.c = incidence[:-2, caps]
        self.input_c = incidence[-2, caps]
        self.gc = g[caps]
        # I_cap = G_cap * voltage + history. Incidence preserves both pin signs.
        b = incidence[:-2]
        matrix = (b * g) @ b.T
        rhs = np.column_stack((-b @ (g * incidence[-2]), -self.c))
        if not np.isfinite(matrix).all() or np.linalg.cond(matrix) > 1e10:
            raise ValueError("The passive network is floating or ill-conditioned.")
        self.matrix = matrix[:k, :k]
        self.drive = rhs[:k]
        if interior:
            # v_linear = response @ [IN, histories] - loading @ v_active
            response = np.linalg.solve(matrix[k:, k:], np.column_stack((matrix[k:, :k], rhs[k:])))
            self.loading, self.response = response[:, :k], response[:, k:]
            self.matrix = self.matrix - matrix[:k, k:] @ self.loading
            self.drive = self.drive - matrix[:k, k:] @ self.response
        self.history = np.zeros(len(caps))
        self.previous = np.zeros(k)

    def step(self, x, *, max_updates=32):
        """Return ordered node voltages and the number of Newton updates."""
        if not np.isfinite(x) or abs(x) > 1:
            raise ValueError("Use a finite input between -1 V and +1 V.")
        if max_updates < 0:
            raise ValueError("The Newton update limit cannot be negative.")
        state = np.concatenate(([x], self.history))
        rhs = self.drive @ state
        v = self.previous.copy()
        try:
            with np.errstate(over="raise", invalid="raise", divide="raise"):
                for count in range(max_updates + 1):
                    argument = (self.d.T @ v + self.input_d * x) * self.scale
                    currents = self.isat * np.expm1(argument)
                    residual = self.matrix @ v + self.d @ currents - rhs
                    if np.max(np.abs(residual)) <= 1e-12:
                        break
                    if count == max_updates:
                        raise ConvergenceError("Newton update limit reached.")
                    slope = self.isat * self.scale * np.exp(argument)
                    delta = np.linalg.solve(self.matrix + (self.d * slope) @ self.d.T, residual)
                    # Limit the voltage step, never the accepted Shockley current.
                    v -= delta / max(1., np.max(np.abs(self.d.T @ delta)) / .1)
                values = v
                if self.interior:
                    values = np.concatenate((v, self.response @ state - self.loading @ v))
                drops = self.c.T @ values + self.input_c * x
                history = -self.history - 2 * self.gc * drops
        except (FloatingPointError, np.linalg.LinAlgError) as exc:
            raise ConvergenceError("Nonfinite or singular Newton solve.") from exc
        if not np.isfinite(values).all() or not np.isfinite(history).all():
            raise ConvergenceError("Nonfinite circuit state.")
        self.previous, self.history = v, history
        return dict(zip(self.nodes, values)), count
