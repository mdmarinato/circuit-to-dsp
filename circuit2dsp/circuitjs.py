"""Read a passive CircuitJS drawing with one sweep, output probe and ground."""
from collections import Counter
from decimal import Decimal, InvalidOperation

from circuit2dsp.circuit_graph import normalize_record_text


def passive_lines(text):
    """Preserve line numbers. Only explicit wire endpoints join CircuitJS nets."""
    if len(text) > 65536:
        raise ValueError("Use a small passive CircuitJS drawing.")
    wires, elements, ports = {}, [], {}
    grounds = set()
    lines = normalize_record_text(text).splitlines()
    result = [""] * len(lines)

    def root(point):
        wires.setdefault(point, point)
        while wires[point] != point:
            point = wires[point]
        return point

    for row, line in enumerate(lines):
        tokens = line.split()
        if not tokens or tokens[0] in {"o", "h"} or (row == 0 and tokens[0] == "$"):
            continue
        kind = tokens[0]
        if kind not in {"w", "g", "O", "170", "r", "c", "l"} or len(tokens) < 6:
            raise ValueError(f"Unsupported CircuitJS element on line {row + 1}.")
        if len(wires) >= 256 or len(elements) >= 64:
            raise ValueError("Too many CircuitJS nodes or elements.")
        x, y, u, v = map(int, tokens[1:5])
        first, last = (x, y), (u, v)
        if kind == "w":
            wires[root(first)] = root(last)
        elif kind in {"170", "O", "g"}:
            port = {"170": "in", "O": "out", "g": "0"}[kind]
            if kind == "g":
                if first in grounds:
                    raise ValueError("Duplicate ground symbol.")
                grounds.add(first)
                if port in ports:
                    wires[root(first)] = root(ports[port])
            elif port in ports:
                raise ValueError("Use a single input and probe.")
            ports[port] = first
        else:
            if len(tokens) < 7:
                raise ValueError("Missing CircuitJS component value.")
            if tokens[5] != "0" or len(tokens[6]) > 32:
                raise ValueError("Use plain passive components and short SI values.")
            if len(tokens) > 7 and (kind == "r" or tokens[7:] not in (["0"], ["0.0"])):
                raise ValueError("Use zero initial conditions in the CircuitJS drawing.")
            try:
                value = Decimal(tokens[6])
            except InvalidOperation as exc:
                raise ValueError("Invalid CircuitJS component value.") from exc
            if not value.is_finite() or value <= 0 or not -18 <= value.adjusted() <= 12:
                raise ValueError("Unsupported CircuitJS magnitude.")
            elements.append((row, kind, first, last, format(value, "f")))

    nets = {root(point): name for name, point in ports.items()}
    if len(nets) != 3:
        raise ValueError("Expected distinct sweep, output probe and ground nodes.")
    counts, contacts = Counter(), Counter()
    for row, kind, first, last, value in elements:
        counts[kind] += 1
        nodes = [nets.setdefault(root(p), f"n{len(nets)}") for p in (first, last)]
        contacts.update(nodes)
        result[row] = f"{kind}{counts[kind]} {' '.join(nodes)} {value}"
    if any(contacts[name] < (1 if name in ports else 2) for name in nets.values()):
        raise ValueError("The CircuitJS drawing has an open terminal.")
    return "\n".join(result)
