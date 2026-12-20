"""Static Shockley junctions at 27 °C. These are explicit idealized models."""

# Saturation current (A), emission coefficient. No capacitance or breakdown.
MODELS = {"dred": (1e-18, 2.0), "dsi": (1e-12, 1.0), "dschottky": (1e-7, 1.05), "dge": (2e-6, 1.3)}
THERMAL_V = 8.617333262145e-5 * 300.15


def diode_port(parts):
    indices = [i for i, part in enumerate(parts) if part["kind"] == "d"]
    if not indices:
        return None
    if len(indices) > 4 or any(p["kind"] not in {"r", "c", "d"} for p in parts):
        raise ValueError("Use fixed R/C branches and up to four diodes across one node pair.")
    if any(not 1 <= p["value"] <= 1e6 for p in parts if p["kind"] == "r"):
        raise ValueError("Use resistances from 1 ohm to 1 megohm in diode networks.")
    terminals = [tuple(pin["node"] for pin in parts[i]["pins"]) for i in indices]
    if any(set(pair) != set(terminals[0]) for pair in terminals):
        if any("0" not in pair or "in" in pair for pair in terminals):
            raise ValueError("Two diode ports require grounded junctions.")
        shunts = {}
        for i, pair in zip(indices, terminals):
            node = pair[0] if pair[1] == "0" else pair[1]
            if parts[i]["literal"] == "dge":
                raise ValueError("DGE exceeds the verified reverse-current error in two-port ladders.")
            term = junction(
                parts[i]["literal"], 1 if pair[1] == "0" else -1, "v" if node == "out" else "u"
            )
            shunts.setdefault(node, []).append(term)
        if len(shunts) != 2 or "out" not in shunts:
            raise ValueError("Use two shunts, one at OUT.")
        input_pair = (set(shunts) - {"out"}) | {"in"}
        for part in parts:
            if part["kind"] == "c":
                pair = {pin["node"] for pin in part["pins"]}
                if "in" in pair and pair != input_pair:
                    raise ValueError("Input capacitors must connect IN to the first diode shunt.")
        return shunts
    terms = []
    for i, pair in zip(indices, terminals):
        terms.append(junction(parts[i]["literal"], 1 if pair == terminals[0] else -1))
    return indices[0], " + ".join(terms)


def diode_lines(port, incidence, matrix, volts, output, states, dynamic, update, expression):
    """Reduce the linear companion network to a Thevenin source seen by one nonlinear port."""
    import numpy as np

    index, current = port
    direction = incidence[1:-1, index]
    impedance = np.linalg.solve(matrix, direction)
    resistance = direction @ impedance
    drive = direction @ volts
    drive[0] += incidence[0, index]
    if resistance <= 0 or abs(drive[0]) < 1e-12 or abs(impedance[output]) < 1e-12:
        raise ValueError("The diode port must be driven and affect OUT.")
    # The passive junction current is monotone with I(0) = 0. Its solution
    # lies between zero and the unloaded port voltage for either polarity.
    declarations = "\n".join(f"  mem {name};" for name in states)
    lines = f"""// Static Shockley junctions at 27 C. Input in volts, tested within +/-1 V.
fun filter_sample(x:real, setting:real) : real {{
{declarations}
  val drive = {expression(drive)};
  val lo = -abs(drive);
  val hi = abs(drive);
  val i = 0;
  while (i < 32) {{
    val v = 0.5 * (lo + hi);
    val current = {current};
    if (v + {resistance:.16e} * current < drive) {{ lo = v; }} else {{ hi = v; }}
    i = i + 1;
  }}
  val correction = (0.5 * (lo + hi) - drive) / {resistance:.16e};
  val y = {expression(volts[output])} + ({impedance[output]:.16e}) * correction;""".splitlines()
    # Capacitors store minus twice their last drop minus their old history.
    # Apply the nonlinear voltage correction to every drop before committing.
    for i, j in enumerate(dynamic):
        factor = -2 * incidence[1:-1, j] @ impedance
        lines.append(f"  val next_{i} = {expression(update[i])} + ({factor:.16e}) * correction;")
    lines.extend(f"  {state} = next_{i};" for i, state in enumerate(states))
    lines.append("  return y;")
    return lines

def junction(model, sign, variable="v"):
    if model not in MODELS:
        raise ValueError("Use DSI, DGE, DRED or DSCHOTTKY diodes.")
    current, emission = MODELS[model]
    return f"({sign * current:.16e}) * (exp(({sign / (THERMAL_V * emission):.16e}) * {variable}) - 1.0)"


def ladder_lines(shunts, nodes, matrix, rhs, states, input_signs, expression):
    """Eliminate the upstream voltage using OUT KCL for two grounded shunts."""
    if set(nodes) != set(shunts):
        raise ValueError("A diode ladder needs exactly two unknown voltages.")
    end = nodes.index("out")
    start = 1 - end
    link = -matrix[start, end]
    if link <= 0 or rhs[start, 0] <= 0 or rhs[end, 0] != 0:
        raise ValueError("Drive the first shunt through a resistor or capacitor and connect it to OUT.")
    # A capacitor connected to IN drives its shunt toward x +/- history.
    # A bridge can add its entire history to the largest terminal drive.
    lines = ["// Two grounded Shockley shunts at 27 C, tested within +/-1 V.",
             "fun filter_sample(x:real, setting:real) : real {"]
    lines.extend(f"  mem {name};" for name in states)
    lines.append("  val bound = abs(x);")
    bridges = []
    updates = []
    for i, (name, sign) in enumerate(zip(states, input_signs), start=1):
        if rhs[start, i] and rhs[end, i]:
            bridges.append(name)
            node, voltage = start, "(required - v)"
        else:
            if sign:
                drive = f"x + {name}" if sign > 0 else f"x - {name}"
                node, voltage = start, "(required - x)"
            else:
                drive = name
                node, voltage = (start, "required") if rhs[start, i] else (end, "v")
            lines.append(f"  if (abs({drive}) > bound) {{ bound = abs({drive}); }}")
        # rhs = -G times branch incidence. A reversed capacitor also has
        # the opposite stored voltage, with identical terminal behavior.
        factor = -2 if rhs[node, i] < 0 else 2
        updates.append(f"  {name} = {factor}.0 * {voltage} - {name};")
    for name in bridges:
        lines.append(f"  bound = bound + abs({name});")

    upstream = " + ".join(shunts[nodes[start]])
    downstream = " + ".join(shunts["out"])
    # For increasing OUT, both the required upstream voltage and the
    # upstream KCL residual increase. Clamp the diode exponent's argument
    # on out-of-range trials only. Keep the true required voltage for KCL.
    lines.extend(f"""  val injection = {expression(rhs[start])};
  val bias = {expression(rhs[end])};
  val lo = -bound;
  val hi = bound;
  val v = 0.0;
  val required = 0.0;
  val i = 0;
  while (i < {40 if states else 32}) {{
    v = 0.5 * (lo + hi);
    val load = {downstream};
    required = (v * {matrix[end, end]:.16e} + load - bias) / {link:.16e};
    val u = required;
    if (u > bound) {{ u = bound; }}
    if (u < -bound) {{ u = -bound; }}
    val current = {upstream};
    val residual = {matrix[start, start]:.16e} * required + current - {link:.16e} * v;
    if (residual < injection) {{ lo = v; }} else {{ hi = v; }}
    i = i + 1;
  }}""".splitlines())
    lines.extend(updates)
    lines.append("  return v;" if states else "  return 0.5 * (lo + hi);")
    return lines
