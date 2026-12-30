"""Recognize and model a bounded CircuitJS single-supply relaxation oscillator."""

from hashlib import sha256
from io import BytesIO
from math import exp, isfinite, log, pi
from pathlib import Path
import base64
import re
import struct
import subprocess
import wave

from .circuitjs_timer_feedback import timer_feedback_inspection
from circuit2dsp.circuit_graph import normalize_record_text

ROOT = Path(__file__).resolve().parents[1]
RATE = 48_000
DEMO_SECONDS = 2
MAX_CTZ = 4096
MAX_TEXT = 8192
DECODER = """
const fs = require('node:fs');
const lz = require('lz-string');
const input = fs.readFileSync(0, 'ascii');
const result = lz.decompressFromEncodedURIComponent(input);
if (!result || result.length > 8192 || lz.compressToEncodedURIComponent(result) !== input)
  process.exit(2);
process.stdout.write(result);
"""


def decode_circuitjs(raw, *, compressed):
    if not compressed:
        if not 0 < len(raw) <= MAX_TEXT:
            raise ValueError("Use a small CircuitJS text drawing.")
        text = raw.decode("utf-8-sig")
        normalize_record_text(text)
        return text
    if len(raw) > MAX_TEXT:
        raise ValueError("Use a small CircuitJS .ctz export.")
    data = raw.strip()
    if not 0 < len(data) <= MAX_CTZ or not re.fullmatch(rb"[A-Za-z0-9+\-$]+", data):
        raise ValueError("Expected a small CircuitJS .ctz export, not a URL.")
    try:
        decoded = subprocess.run(["node", "--max-old-space-size=32", "-e", DECODER],
                                 input=data, cwd=ROOT, capture_output=True, check=True, timeout=3)
    except FileNotFoundError as exc:
        raise ValueError("Install Node.js and run npm ci to decode CircuitJS exports.") from exc
    except subprocess.SubprocessError as exc:
        raise ValueError("Invalid or oversized compressed CircuitJS drawing.") from exc
    if not 0 < len(decoded.stdout) <= MAX_TEXT:
        raise ValueError("CircuitJS drawing is too large.")
    text = decoded.stdout.decode("utf-8")
    # Validate before any passive, inspection or oscillator dispatch. Keep
    # the exact decoded spelling for source/decoded provenance hashes.
    normalize_record_text(text)
    return text


def _point(token):
    if not re.fullmatch(r"-?[0-9]{1,5}", token):
        raise ValueError("Unsupported CircuitJS coordinate.")
    return int(token)


def _number(token):
    if len(token) > 40 or not re.fullmatch(r"[+-]?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?", token):
        raise ValueError("Unsupported CircuitJS component value.")
    value = float(token)
    if not isfinite(value):
        raise ValueError("CircuitJS values must be finite.")
    return value


def inspect_oscillator(text):
    """Check component incidence and flags, independent of file name or digest."""
    text = normalize_record_text(text)
    rows = [(i, line.split()) for i, line in enumerate(text.splitlines(), 1) if line.strip()]
    if not rows or len(rows) > 60 or len(rows[0][1]) != 7 or rows[0][1][:2] != ["$", "1"]:
        raise ValueError("Unsupported CircuitJS simulator header.")
    if not all(isfinite(_number(value)) for value in rows[0][1][2:]):
        raise ValueError("Invalid CircuitJS simulator header.")
    parent, elements, export_order, scopes = {}, [], [], []

    def net(point):
        parent.setdefault(point, point)
        while parent[point] != point:
            point = parent[point]
        return point

    def add(row, kind, pins, values=()):
        elements.append((row, kind, pins, values))
        export_order.append(kind)
        for point in pins:
            net(point)

    for row, tokens in rows[1:]:
        kind = tokens[0]
        if kind == "o" and len(tokens) == 9:
            scopes.append(tokens)
            continue
        if len(tokens) < 6:
            raise ValueError(f"Invalid CircuitJS row {row}.")
        x, y, u, v = map(_point, tokens[1:5])
        a, b = (x, y), (u, v)
        flag, fields = tokens[5], tokens[6:]
        if kind == "w" and flag == "0" and not fields and a != b and (x == u or y == v):
            parent[net(a)] = net(b)
            export_order.append(kind)
        elif kind == "g" and flag == "0" and not fields:
            add(row, kind, (a,))
        elif kind == "R" and flag == "0" and len(fields) == 6 and tuple(map(_number, fields)) == (
                0, 40, 5, 0, 0, .5):
            add(row, kind, (a,), (5.,))
        elif kind == "a" and flag == "8" and y == v and u - x >= 64 and len(fields) == 6 and (
                tuple(map(_number, fields)) == (5, 0, 1e6, 0, 0, 1e5)):
            add(row, kind, ((x, y - 16), (x, y + 16), b))
        elif kind == "211" and flag == "0" and len(fields) == 3 and fields[:2] == ["1", "8000"] and fields[2] in ("1", "2"):
            add(row, kind, (a,), (fields[2],))
        elif kind == "174" and flag == "1" and (u - x, v - y) == (-64, -32) and (
                len(fields) == 3 and fields[2] == "Resistance"):
            limit, travel = map(_number, fields[:2])
            setting = round((travel - .005) / .0099)
            if (not 1_000 <= limit <= 1_000_000 or not 0 <= setting <= 100
                    or abs(travel - (.005 + setting * .0099)) > 1e-10):
                raise ValueError("Expected a native CircuitJS potentiometer setting.")
            add(row, kind, (a, (u, y), ((x + u) // 2, v)), (limit, travel))
        elif kind in {"r", "c"} and flag == "0" and a != b and (x == u or y == v) and len(fields) == (1 if kind == "r" else 2):
            value = _number(fields[0])
            if kind == "r" and not 1 <= value <= 1e7:
                raise ValueError("Unsupported timing resistor.")
            if kind == "c" and (not 1e-9 <= value <= 1e-6 or abs(_number(fields[1])) > .01):
                raise ValueError("Unsupported timing capacitor or saved initial state.")
            add(row, kind, (a, b), (value,))
        else:
            raise ValueError(f"Unsupported CircuitJS element or settings on row {row}.")

    by_kind = {kind: [item for item in elements if item[1] == kind] for kind in set(export_order)}
    if {k: len(v) for k, v in by_kind.items() if k != "w"} != {
            "a": 2, "c": 1, "r": 5, "g": 1, "R": 1, "174": 1, "211": 2}:
        raise ValueError("Expected the supported two-output relaxation oscillator topology.")
    ports = {e[3][0]: net(e[2][0]) for e in by_kind["211"]}
    if set(ports) != {"1", "2"}:
        raise ValueError("Expected distinct Audio Out and Audio 2 probe labels.")
    for scope in scopes:
        if not re.fullmatch(r"[0-9]{1,2}", scope[1]) or not 0 <= int(scope[1]) < len(export_order):
            raise ValueError("Invalid CircuitJS scope trace.")
        if export_order[int(scope[1])] != "211":
            raise ValueError("Only scopes attached to the supported audio probes are accepted.")
        for number in scope[2:]:
            _number(number)
    amps = {net(e[2][2]): tuple(map(net, e[2][:2])) for e in by_kind["a"]}
    if set(amps) != set(ports.values()):
        raise ValueError("Audio probes must be attached to the two amplifier outputs.")
    main, buffered = ports["1"], ports["2"]
    timing, pos = amps[main]
    if amps[buffered] != (buffered, timing):
        raise ValueError("Audio 2 must be a unity buffer of the timing node.")
    ground, supply = (net(by_kind[k][0][2][0]) for k in ("g", "R"))
    _, _, c_pins, (cap,) = by_kind["c"][0]
    cap_nodes = set(map(net, c_pins))
    if len(cap_nodes) != 2 or timing not in cap_nodes:
        raise ValueError("Timing capacitor must connect timing to bias.")
    [bias] = cap_nodes - {timing}
    _, _, pot_pins, (limit, travel) = by_kind["174"][0]
    pot_a, pot_b, wiper = map(net, pot_pins)
    if len({main, buffered, timing, pos, ground, supply, bias, pot_b}) != 8 or pot_a != main or wiper != main:
        raise ValueError("Expected a strapped, unswapped timing pot and eight distinct nets.")
    edges = {}
    for _, _, pins, (r,) in by_kind["r"]:
        edge = frozenset(map(net, pins))
        if len(edge) != 2 or edge in edges:
            raise ValueError("Unexpected resistor short or duplicate branch.")
        edges[edge] = r
    expected = {frozenset((main, pos)): 1e4, frozenset((pos, bias)): 1e5,
                frozenset((bias, supply)): 1e4, frozenset((bias, ground)): 1e4}
    timing_edge = frozenset((pot_b, timing))
    if set(edges) != expected.keys() | {timing_edge} or any(edges[k] != r for k, r in expected.items()):
        raise ValueError("The feedback, bias or timing resistor connections differ.")
    names = {main:"audio_out", buffered:"audio_2", timing:"timing", pos:"positive_feedback",
             ground:"ground", supply:"supply", bias:"bias", pot_b:"pot_end"}
    if {net(point) for point in parent} != names.keys():
        raise ValueError("CircuitJS drawing contains an isolated wire.")
    timing_r = limit * (1 - travel) + edges[timing_edge]
    rb = 1 / (1 / 5000 + 1 / 110000)
    coupling = rb / 110000
    divider = rb / (timing_r + rb)
    alpha = 100000 / 110000
    beta = alpha * (1 - divider) / (1 - alpha * divider)
    tau = (timing_r + rb) * cap
    half = tau * log((1 + beta) / (1 - beta))
    if not 15 <= 1 / (2 * half) <= 1200:
        raise ValueError("Timing values are outside this preview's frequency range.")
    contacts = [{"row": row, "part": kind, "positions": [list(p) for p in pins],
                 "nets": [names[net(p)] for p in pins]} for row, kind, pins, _ in elements]
    return {"timing_ohms": timing_r, "capacitance_f": cap, "frequency_hz": 1 / (2 * half),
            "half_period_s": half, "tau_s": tau, "beta": beta,
            "bias_coupling": coupling, "bias_divider": divider, "pin_evidence": contacts}


def emit_c(evidence):
    """Emit the modeled steady-state pair in volts; no startup claim."""
    half, tau, beta, coupling, divider = (
        evidence[key] for key in ("half_period_s", "tau_s", "beta", "bias_coupling", "bias_divider"))
    return f"""/* CircuitJS relaxation oscillator: ideal steady state, not op-amp startup. */
#include <math.h>

typedef struct {{ double phase; }} CircuitJSOscillator;

void circuitjs_init(CircuitJSOscillator *osc)
{{
    osc->phase = 0.0;
}}

void circuitjs_next(CircuitJSOscillator *osc, double *audio_out, double *audio_2)
{{
    const int high = osc->phase < 1.0;
    const double half_phase = high ? osc->phase : osc->phase - 1.0;
    const double rest_bias = 2.5 + (high ? 2.5 : -2.5) * {coupling:.17g};
    const double output = high ? 5.0 : 0.0;
    const double final_cap = output - rest_bias;
    const double cap = final_cap * (1.0 - (1.0 + {beta:.17g}) *
        exp(-half_phase * {half:.17g} / {tau:.17g}));
    *audio_out = output;
    *audio_2 = rest_bias + {divider:.17g} * (final_cap - cap) + cap;
    osc->phase += 1.0 / (48000.0 * {half:.17g});
    if (osc->phase >= 2.0) osc->phase -= 2.0;
}}
"""


def _preview(evidence):
    half, tau, beta, coupling, divider = (
        evidence[key] for key in ("half_period_s", "tau_s", "beta", "bias_coupling", "bias_divider"))
    samples = bytearray()
    phase = 0.
    step = 1 / (RATE * half)
    size = RATE * DEMO_SECONDS
    for n in range(size):
        high = phase < 1
        near = phase if high else phase - 1
        rest = 2.5 + (2.5 if high else -2.5) * coupling
        first = 5. if high else 0.
        final = first - rest
        cap = final * (1 - (1 + beta) * exp(-near * half / tau))
        other = rest + divider * (final - cap) + cap
        # The WAV is centered and scaled for preview; exports remain in volts.
        scale = 32767 * .16 * min(1., n / 480, (size - 1 - n) / 480)
        samples.extend(struct.pack("<hh", round((first - 2.5) * scale),
                                   round((other - 2.5) * scale)))
        phase += step
        if phase >= 2:
            phase -= 2
    stream = BytesIO()
    with wave.open(stream, "wb") as writer:
        writer.setparams((2, 2, RATE, 0, "NONE", "not compressed"))
        writer.writeframes(samples)
    return stream.getvalue()


def buffered_partials(evidence):
    """Analytic Fourier bytes of Audio 2 for a transposed, band-limited voice."""
    from .schmitt_audio import MAX_HARMONICS, segment_integral

    half = evidence["half_period_s"]
    # In the high half-cycle, the centered buffer output is 2.5 - A exp(-t/tau).
    # The second half is its negative, so even harmonics cancel exactly.
    amplitude = -2.5 * (1 - evidence["bias_coupling"]) * (1 + evidence["beta"]) * (
        1 - evidence["bias_divider"])
    coefficients = [
        segment_integral(half, evidence["tau_s"], 2.5, amplitude, pi * k / half) / half
        if k % 2 else 0j for k in range(1, MAX_HARMONICS + 1)
    ]
    scale = .6 / sum(2 * abs(c) for c in coefficients)
    return b"".join(struct.pack("<ff", 2 * scale * c.real, -2 * scale * c.imag) for c in coefficients)


def oscillator_artifacts(raw, *, compressed):
    text = decode_circuitjs(raw, compressed=compressed)
    return _oscillator_artifacts(raw, text, compressed=compressed)


def inspect_bipolar_relaxation(text):
    """Extract contacts and stored voltages only; do not emit or simulate anything."""
    if any(ord(ch) < 32 and ch not in "\t\r\n" or ord(ch) > 126 for ch in text):
        raise ValueError("Use an ASCII CircuitJS drawing.")
    rows = [(n, line.split()) for n, line in enumerate(text.splitlines(), 1) if line.strip()]
    if not rows or len(rows) > 40 or len(rows[0][1]) != 7 or rows[0][1][:2] != ["$", "1"]:
        raise ValueError("Unsupported bipolar simulator header.")
    max_step = _number(rows[0][1][2])
    for token in rows[0][1][3:]:
        _number(token)
    if not 1e-9 <= max_step <= 1e-3:
        raise ValueError("Unsupported maximum time step.")

    parents, parts, scopes, records = {}, {}, [], []

    def root(point):
        parents.setdefault(point, point)
        while parents[point] != point:
            point = parents[point]
        return point

    for number, tokens in rows[1:]:
        tag = tokens[0]
        if tag == "o" and len(tokens) in (9, 10):
            if not re.fullmatch(r"[0-9]{1,2}", tokens[1]):
                raise ValueError("Invalid scope attachment.")
            scopes.append(int(tokens[1]))
            for field in tokens[2:]:
                _number(field)
            continue
        if len(tokens) < 6 or tokens[5] != "0":
            raise ValueError(f"Unsupported bipolar drawing flags on row {number}.")
        x, y, u, v = map(_point, tokens[1:5])
        a, b = (x, y), (u, v)
        data = tokens[6:]
        if a == b or (x != u and y != v):
            raise ValueError(f"Unsupported bipolar drawing geometry on row {number}.")
        if tag == "w" and not data:
            parents[root(a)] = root(b)
        else:
            if tag == "g" and not data:
                pins, values = (a,), ()
            elif tag == "a" and y == v and u-x >= 64 and len(data) == 5:
                high, low, gain, minus, plus = map(_number, data)
                if not (3 <= high <= 18 and -18 <= low <= -3 and gain == 1e6
                        and low <= minus <= high and low <= plus <= high):
                    raise ValueError("The bipolar amplifier settings are outside this profile.")
                pins, values = ((x, y-16), (x, y+16), b), (high, low, minus, plus)
            elif tag == "r" and len(data) == 1:
                resistance = _number(data[0])
                if not 1 <= resistance <= 1e7:
                    raise ValueError("Unsupported bipolar resistor value.")
                pins, values = (a, b), (resistance,)
            elif tag == "c" and len(data) == 2:
                capacitance, saved = map(_number, data)
                if not 1e-9 <= capacitance <= 1e-5 or abs(saved) > 18:
                    raise ValueError("Unsupported timing capacitor or saved state.")
                pins, values = (a, b), (capacitance, saved)
            elif tag == "211" and data == ["1", "8000", "1"]:
                pins, values = (a,), ()
            else:
                raise ValueError(f"Unsupported bipolar drawing record on row {number}.")
            parts.setdefault(tag, []).append((number, pins, values))
            for pin in pins:
                root(pin)
        records.append(tag)

    if {tag: len(items) for tag, items in parts.items()} != {
            "a": 1, "r": 3, "c": 1, "g": 2, "211": 1}:
        raise ValueError("Expected one bipolar amplifier and one complete RC feedback loop.")
    if (len(scopes) != 2 or any(index >= len(records) for index in scopes)
            or {records[index] for index in scopes} != {"c", "211"}):
        raise ValueError("Expected one timing and one output scope.")
    ground_a, ground_b = (root(item[1][0]) for item in parts["g"])
    # Ground symbols denote the same node even when drawn at separate points.
    parents[ground_a] = ground_b
    _, amp, (high, low, minus, plus) = parts["a"][0]
    timing, feedback, output = map(root, amp)
    ground = root(ground_b)
    aliases = {timing: "timing", feedback: "feedback", output: "out", ground: "ground"}
    if (len(aliases) != 4 or {root(p) for p in parents} != set(aliases)
            or root(parts["211"][0][1][0]) != output):
        raise ValueError("Expected four distinct, fully connected bipolar nets.")
    cap_row, cap_pins, (capacitance, saved) = parts["c"][0]
    if tuple(map(root, cap_pins)) != (timing, ground) or abs(minus - saved) > 1e-9:
        raise ValueError("The timing capacitor orientation or saved input does not match.")
    edges = {}
    for row, pins, (ohms,) in parts["r"]:
        pair = frozenset(map(root, pins))
        if pair in edges:
            raise ValueError("Duplicate bipolar resistive branch.")
        edges[pair] = {"line": row, "ohms": ohms}
    expected = [frozenset((output, timing)), frozenset((output, feedback)), frozenset((feedback, ground))]
    if set(edges) != set(expected):
        raise ValueError("The feedback divider or timing resistor does not match the profile.")

    return {
        "saturation_limits_v": [low, high], "max_time_step_s": max_step,
        "saved_amplifier_inputs_v": {"inverting": minus, "noninverting": plus},
        "timing_capacitor": {"line": cap_row, "farads": capacitance, "saved_voltage_v": saved},
        "timing_resistor": edges[expected[0]],
        "feedback_resistors": {"out_to_feedback": edges[expected[1]], "feedback_to_ground": edges[expected[2]]},
        "pin_evidence": [
            {"line": row, "part": tag, "positions": [list(pin) for pin in pins],
             "nets": [aliases[root(pin)] for pin in pins]}
            for tag, entries in parts.items() for row, pins, _ in entries
        ],
    }


def bipolar_inspection_report(raw, text=None):
    """Return a read-only receipt for this exact topology, or no match."""
    if text is None:
        if not raw.removeprefix(b"\xef\xbb\xbf").startswith(b"$ "):
            return None
        try:
            text = decode_circuitjs(raw, compressed=False)
        except ValueError:
            return None
    try:
        evidence = inspect_bipolar_relaxation(text)
    except ValueError:
        return None
    return {
        "kind": "circuitjs_bipolar_inspection",
        "inspection": {
            "scope": "bipolar_relaxation_inspection_only",
            "source_sha256": sha256(raw).hexdigest(),
            "decoded_sha256": sha256(text.encode()).hexdigest(),
            "simulation_executed": False, "export_ready": False,
            **evidence,
        },
        "message": ("Bipolar oscillator inspected. Stored state was read, not reset or simulated. "
                    "No DSP export is available. The previous circuit remains active."),
    }


def circuitjs_read_only_report(raw, text=None):
    if text is None:
        if not raw.removeprefix(b"\xef\xbb\xbf").startswith(b"$ "):
            return None
        try:
            text = decode_circuitjs(raw, compressed=False)
        except ValueError:
            return None
    return timer_feedback_inspection(raw, text) or bipolar_inspection_report(raw, text)


def studio_circuitjs_import(raw, *, compressed):
    """Decode once and only use the matching typed circuit profile."""
    text = decode_circuitjs(raw, compressed=compressed)
    if not text.startswith("$ "):
        return None, _oscillator_artifacts(raw, text, compressed=compressed)
    from circuit2dsp.circuit_graph import parse_text_netlist
    try:
        return parse_text_netlist(text), None
    except ValueError as passive_error:
        report = circuitjs_read_only_report(raw, text)
        if report is not None:
            return None, report
        try:
            return None, _oscillator_artifacts(raw, text, compressed=compressed)
        except ValueError as oscillator_error:
            # Keep both diagnoses when neither profile accepts the file. Parser
            # errors can include an input token, so bound and flatten each reason.
            def reason(error):
                return " ".join(str(error).split())[:160]

            raise ValueError(
                f"Passive circuit: {reason(passive_error)} "
                f"Catalog oscillator: {reason(oscillator_error)}"
            ) from oscillator_error


def _oscillator_artifacts(raw, text, *, compressed):
    evidence = inspect_oscillator(text)
    source = emit_c(evidence)
    audio = _preview(evidence)
    from .schmitt_voice import render_voice
    instrument = buffered_partials(evidence)
    voice = render_voice(instrument)
    vult = (ROOT / "web/references/falstad_oscillator.vult").read_text(encoding="ascii")
    nominal = (evidence["timing_ohms"] == 100500
               and abs(evidence["capacitance_f"] - 39e-9) < 1e-23)
    if not nominal:
        literal = "return oscillator(channel, 100500.0, 39.0e-9);"
        if vult.count(literal) != 1:
            raise ValueError("Cannot specialize the CircuitJS oscillator model.")
        vult = vult.replace(literal, "return oscillator(channel, "
                            f"{evidence['timing_ohms']:.15e}, {evidence['capacitance_f']:.15e});")
    h = lambda data: sha256(data).hexdigest()
    return {
        "kind": "generated_circuitjs_schmitt", "title": "CircuitJS relaxation oscillator",
        "source_format": "circuitjs_ctz" if compressed else "circuitjs_text",
        "scope": "steady_state_ideal_rails",
        "reference": "catalog_nominal_settings" if nominal else "no_saved_trace_for_variant",
        "channel_names": ["Audio Out", "Audio 2"],
        "sample_rate_hz": RATE, "duration_s": DEMO_SECONDS,
        "source_sha256": h(raw), "decoded_sha256": h(text.encode()),
        "c_source": source, "c_sha256": h(source.encode("ascii")),
        "vult_source": vult, "vult_sha256": h(vult.encode("ascii")),
        "keyboard_scope": "mono_buffered_audio_2_transposed_steady_state",
        "keyboard_fourier_f32le": base64.b64encode(instrument).decode("ascii"),
        "keyboard_sha256": h(instrument),
        "voice_c_source": voice, "voice_c_sha256": h(voice.encode("ascii")),
        "wav": base64.b64encode(audio).decode("ascii"), "wav_sha256": h(audio),
        **evidence,
    }
