"""Static Shockley junctions at 27 °C. These are explicit idealized models."""

# Saturation current (A), emission coefficient. No capacitance or breakdown.
MODELS = {"dsi": (1e-12, 1.0), "dschottky": (1e-7, 1.05)}
THERMAL_V = 8.617333262145e-5 * 300.15


def diode_port(parts):
    indices = [i for i, part in enumerate(parts) if part["kind"] == "d"]
    if not indices:
        return None
    if len(indices) > 4 or any(p["kind"] not in {"r", "d"} for p in parts):
        raise ValueError("Use fixed resistors and up to four diodes across one node pair.")
    if any(not 1 <= p["value"] <= 1e6 for p in parts if p["kind"] == "r"):
        raise ValueError("Use resistances from 1 ohm to 1 megohm in diode networks.")
    terminals = [tuple(pin["node"] for pin in parts[i]["pins"]) for i in indices]
    terms = []
    for i, pair in zip(indices, terminals):
        model = parts[i]["literal"]
        if model not in MODELS or set(pair) != set(terminals[0]):
            raise ValueError("Use DSI or DSCHOTTKY diodes across one node pair.")
        sign = 1 if pair == terminals[0] else -1
        current, emission = MODELS[model]
        terms.append(f"({sign * current:.16e}) * (exp(({sign / (THERMAL_V * emission):.16e}) * v) - 1.0)")
    return indices[0], " + ".join(terms)


def diode_lines(port, incidence, matrix, volts, output):
    """Reduce the resistors to a Thevenin source seen by one nonlinear port."""
    import numpy as np

    index, current = port
    direction = incidence[1:-1, index]
    impedance = np.linalg.solve(matrix, direction)
    resistance = direction @ impedance
    drive = incidence[0, index] + direction @ volts[:, 0]
    if resistance <= 0 or abs(drive) < 1e-12 or abs(impedance[output]) < 1e-12:
        raise ValueError("The diode port must be driven and affect OUT.")
    # The passive junction current is monotone with I(0) = 0. Its solution
    # lies between zero and the unloaded port voltage for either polarity.
    return f"""// Static Shockley network at 27 C. Input in volts, tested within +/-1 V.
fun filter_sample(x:real, setting:real) : real {{
  val drive = ({drive:.16e}) * x;
  val lo = -abs(drive);
  val hi = abs(drive);
  val i = 0;
  while (i < 32) {{
    val v = 0.5 * (lo + hi);
    val current = {current};
    if (v + {resistance:.16e} * current < drive) {{ lo = v; }} else {{ hi = v; }}
    i = i + 1;
  }}
  return ({volts[output, 0]:.16e}) * x + ({impedance[output] / resistance:.16e}) * (0.5 * (lo + hi) - drive);""".splitlines()
