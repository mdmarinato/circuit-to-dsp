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
    terms = []
    for i, pair in zip(indices, terminals):
        model = parts[i]["literal"]
        if model not in MODELS or set(pair) != set(terminals[0]):
            raise ValueError("Use DSI, DGE, DRED or DSCHOTTKY diodes across one node pair.")
        sign = 1 if pair == terminals[0] else -1
        current, emission = MODELS[model]
        terms.append(
            f"({sign * current:.16e}) * (exp(({sign / (THERMAL_V * emission):.16e}) * v) - 1.0)"
        )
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
