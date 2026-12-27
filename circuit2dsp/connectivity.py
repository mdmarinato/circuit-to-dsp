"""Shared diagnostics for the bounded electrical graph solvers."""


def require_ports(nodes):
    missing = [label for node, label in (("in", "IN"), ("out", "OUT"), ("0", "ground (0)"))
               if node not in nodes]
    if missing:
        raise ValueError("Missing required terminals: " + ", ".join(missing) + ".")


def require_driven_graph(adjacent):
    """Keep the solver's IN traversal and minimum-branch rules."""
    seen, pending = set(), ["in"]
    while pending:
        node = pending.pop()
        if node not in seen:
            seen.add(node)
            # Ground can end a path, but two branches sharing only ground
            # do not carry input variations between one another.
            if node != "0":
                pending.extend(adjacent[node])
    unknown = set(adjacent) - {"in", "0"}
    reasons = []
    if disconnected := sorted(unknown - seen):
        reasons.append("No path from IN without crossing ground: " + ", ".join(disconnected) + ".")
    if "0" not in seen:
        reasons.append("No return path from IN to ground (0).")
    if open_terminals := sorted(node for node in unknown if len(adjacent[node]) < 2):
        reasons.append("Open terminals: " + ", ".join(open_terminals) + ".")
    if reasons:
        raise ValueError(" ".join(reasons))
