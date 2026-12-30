"""Read supported circuit PDFs and emit Vult for verified topologies."""
from bisect import bisect_right
from itertools import islice
import json
from io import BytesIO
import hashlib
import math
from pathlib import Path
import re
import subprocess
import sys
import tempfile

import pdfplumber

from circuit2dsp.circuit_graph import netlist_blocks, component_statement, missing_models, parse_netlist, to_netlist
from circuit2dsp.kicad_spice import read_uploaded_netlist
from circuit2vult.triage import summarize_page
from circuit2dsp.passive import passive_source
from circuit2dsp.monotron_symbols import MONOTRON
from circuit2dsp.parallel_rc import parallel_rc_source
from circuit2dsp.rc_ladder import ladder_source
from circuit2dsp.second_order import SecondOrderPrecisionError, second_order_model
from circuit2dsp.vector_kicad import trace_kicad
from circuit2dsp.vector_rc import trace_vector_rc

ROOT = Path(__file__).resolve().parents[1]
PDF_INPUT_ERROR = "Use a supported vector drawing or one selectable .netlist block."


class PdfImportError(ValueError):
    def __init__(self, message, pages):
        super().__init__(message)
        self.pages = pages


def convert(pdf):
    result = analyze(pdf)
    return result["filename"], result["source"]


def read_pdf_circuit(pdf, error=PDF_INPUT_ERROR):
    try:
        with pdfplumber.open(pdf) as doc:
            if len(doc.pages) > 20:
                raise ValueError("Upload a PDF with at most 20 pages.")
            pages = [page.extract_text() or "" for page in doc.pages]
            intake = [summarize_page(page, text) for page, text in zip(doc.pages, pages)]
            if len(pages) == 1 and intake[0]["kind"] == "vector" and ".netlist" not in pages[0].lower():
                page = doc.pages[0]
                try:
                    text, origins = trace_kicad(page) or trace_vector_rc(page)
                    return parse_netlist(text, page=1, vector_origins=origins), text, intake
                except ValueError as exc:
                    raise PdfImportError(str(exc), intake) from exc
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError("The PDF is invalid, encrypted, or unreadable.") from exc

    joined = "\n".join(pages)
    blocks = list(islice(netlist_blocks(joined), 2))
    if len(blocks) != 1:
        if not blocks and any(page["image_objects"] for page in intake):
            error = ("Image-based schematic content needs review. Upload a supported vector PDF "
                     "or provide a verified text netlist.")
        raise PdfImportError(error, intake)
    block = blocks[0]
    try:
        # Validate the complete extracted document before projecting its
        # explicit text block, so outside circuit records cannot vanish.
        graph = parse_netlist(joined, allow_surrounding_prose=True)
    except ValueError as exc:
        raise PdfImportError(str(exc), intake) from exc
    page_starts = []
    line = 1
    for text in pages:
        page_starts.append(line)
        line += text.count("\n") + 1
    for component in graph["components"]:
        global_line = component["origin"]["line"]
        index = bisect_right(page_starts, global_line) - 1
        component["origin"] = {
            "kind": "pdf_text", "page": index + 1, "line": global_line - page_starts[index] + 1,
        }
    return graph, block.body(joined), intake


def pdf_circuit_graph(pdf, error=PDF_INPUT_ERROR):
    graph, _, _ = read_pdf_circuit(pdf, error)
    return graph


def studio_netlist(pdf):
    if hashlib.sha256(pdf.read_bytes()).hexdigest() == MONOTRON:
        return None
    return to_netlist(pdf_circuit_graph(pdf))


def analyze(pdf):
    digest = hashlib.sha256(pdf.read_bytes()).hexdigest()
    if digest == MONOTRON:
        with tempfile.TemporaryDirectory() as work:
            subprocess.run([sys.executable, ROOT / "circuit2vult/circuit2vult.py",
                            pdf.resolve(), "--out", work, "--end", "vultgen"],
                           capture_output=True, check=True, timeout=60)
            blocks = json.loads((Path(work) / "blocks.json").read_text())["blocos"]
            components = json.loads((Path(work) / "components.json").read_text())["componentes"]
            positions = {item["designador"]: item for item in components}
            evidence = []
            for block in blocks:
                matches = [positions[k] for k in block["componentes"] if k in positions]
                if matches:
                    sample = matches[0]
                    evidence.append(f'{block["nome"]}: {len(matches)} candidates; e.g. {sample["designador"]} on page {sample["pagina"]}.')
            return dict(kind="reference", filename="monotron_delay.vult", digest=digest,
                        evidence=evidence, source=(Path(work) / "vultgen/monotron_delay.vult").read_text())
    graph, _, pages = read_pdf_circuit(
        pdf, "Unrecognized schematic. Use a supported vector drawing or include one selectable .netlist block."
    )
    try:
        result = analyze_graph(graph, digest)
    except ValueError as exc:
        raise PdfImportError(str(exc), pages) from exc
    return {**result, "pages": pages}


def analyze_netlist(data, *, markdown=False, setting=1.0):
    graph = read_uploaded_netlist(data, markdown=markdown)
    return analyze_graph(graph, hashlib.sha256(data).hexdigest(), setting=setting)


def pdf_preview(pdf, page_number):
    with pdfplumber.open(pdf) as doc:
        page = doc.pages[page_number - 1]
        x0, y0, x1, y1 = page.cropbox
        resolution = min(144, 1200 * 72 / max(x1 - x0, y1 - y0))
        image = page.to_image(resolution=resolution, antialias=True)
        buffer = BytesIO()
        image.original.save(buffer, format="PNG")
        return image.bbox, buffer.getvalue()


def analyze_graph(graph, digest, *, setting=1.0):
    if not 0.01 <= setting <= 1:
        raise ValueError("Resistance fraction must be between 0.01 and 1.")
    if reason := missing_models(graph):
        raise ValueError(reason)
    if any(part["kind"] == "d" for part in graph["components"]):
        source = passive_source(graph)
        evidence = [component_statement(part) for part in graph["components"]]
        evidence.append("Static Shockley junctions at 27 °C. No junction capacitance, breakdown or series resistance.")
        return dict(kind="diode_network", filename="diode_network.vult", digest=digest,
                    evidence=evidence, control=None, source=source, graph=graph)
    try:
        return specialized_model(graph, digest, setting)
    except SecondOrderPrecisionError:
        # A different realization must not bypass the recognized precision gate.
        raise
    except ValueError as original:
        if any(p["kind"] == "o" for p in graph["components"]):
            try:
                source = passive_source(graph)
            except ValueError as exc:
                raise ValueError(f"{original} Feedback network: {exc}") from exc
            evidence = [component_statement(p) for p in graph["components"]]
            evidence.append("Ideal op-amps with negative feedback at 48 kHz. No swing or slew limits.")
            return dict(kind="feedback_network", filename="feedback_network.vult", digest=digest,
                        evidence=evidence, control=None, source=source, graph=graph)
        if any(part["kind"] not in {"r", "c", "l"} for part in graph["components"]):
            raise
        try:
            source = passive_source(graph)
        except ValueError as exc:
            raise ValueError(f"{original} Passive network: {exc}") from exc
        evidence = [component_statement(part) for part in graph["components"]]
        evidence.append("Fixed passive network · trapezoidal nodal solution at 48 kHz.")
        return dict(kind="passive_network", filename="passive_network.vult", digest=digest,
                    evidence=evidence, control=None, source=source, graph=graph)


def specialized_model(graph, digest, setting):
    parts = {}
    control = None
    first_origin = graph["components"][0]["origin"]
    evidence = ["Page 1 · Vector pin contacts and wire connections traced on the drawing."] if first_origin["kind"] == "pdf_vector" else []
    if any(part["kind"] in ("l", "o") for part in graph["components"]):
        kind, label, source = second_order_model(graph)
        evidence.extend(component_statement(part).upper() for part in graph["components"])
        evidence.append(f"{label} · bilinear transform at 48 kHz.")
        return dict(kind=kind, filename=f"{kind}.vult", digest=digest, evidence=evidence,
                    control=None, source=source, graph=graph)
    if len(graph["components"]) == 4:
        source = parallel_rc_source(graph)
        if source is not None:
            evidence.extend(component_statement(part).upper() for part in graph["components"])
            evidence.append("Loaded parallel RC branch · bilinear transform at 48 kHz.")
            return dict(kind="parallel_rc", filename="parallel_rc.vult", digest=digest,
                        evidence=evidence, control=None, source=source, graph=graph)
    if len(graph["components"]) >= 4:
        source = ladder_source(graph, setting=setting)
        control = next((part["id"].upper() for part in graph["components"] if part["kind"] == "vr"), None)
        evidence.extend(component_statement(part).upper() for part in graph["components"])
        evidence.append("Two-stage RC ladder · trapezoidal nodal update at 48 kHz.")
        return dict(kind="rc_ladder", filename="rc_ladder.vult", digest=digest, evidence=evidence,
                    control=control, source=source, graph=graph)
    for component in graph["components"]:
        name = component["id"]
        variable = component["kind"] == "vr"
        key = "r" if variable else component["kind"]
        if (not re.fullmatch(r"(?:vr|r|c)[0-9]+", name) or key in parts
                or component["literal"].endswith("g")):
            raise ValueError("Use one resistor and one capacitor with positive values.")
        a, b = (pin["node"] for pin in component["pins"])
        magnitude = component["value"]
        parts[key] = ({a, b}, magnitude)
        origin = component["origin"]
        if origin["kind"] == "kicad":
            location = f'KiCad XML {origin["reference"]}'
        else:
            location = f'Page {origin["page"]}' if "page" in origin else f'Netlist line {origin["line"]}'
        unit = "ohms" if key == "r" else "F"
        evidence.append(f"{location} · {component_statement(component).upper()} → "
                        f"{key.upper()} between {a} and {b} ({magnitude:g} {unit}).")
        if variable:
            control = name.upper()
    if set(parts) != {"r", "c"}:
        raise ValueError("The netlist requires both a resistor and a capacitor.")
    (rnodes, r), (cnodes, c) = parts["r"], parts["c"]
    series, shunt = {"in", "out"}, {"out", "0"}
    if (rnodes, cnodes) == (series, shunt):
        kind, sign = "low_pass", "+"
    elif (cnodes, rnodes) == (series, shunt):
        kind, sign = "high_pass", "-"
    else:
        raise ValueError("Unsupported topology. Use nodes in, out and 0.")
    k = 2 * 48000 * r * c
    if not math.isfinite(k) or k <= 0:
        raise ValueError("The RC time constant is out of range.")
    gain = (1 if sign == "+" else k) / (1 + k)
    pole = (k - 1) / (k + 1)
    evidence.append(f"{kind.replace('_', '-')}: R × C = {r*c:.6g} s; nominal cutoff {1/(2*math.pi*r*c):.3g} Hz.")
    if control:
        coefficients = f"""val k = {k:.16e} * setting;
  val gain = {'1.0' if sign == '+' else 'k'} / (1.0 + k);
  val pole = (k - 1.0) / (k + 1.0);"""
    else:
        coefficients = f"val gain = {gain:.16e};\n  val pole = {pole:.16e};"
    source = f"""// Bilinear RC filter, 48000 Hz. setting is the resistance fraction (0.01–1).
fun filter_sample(x:real, setting:real) : real {{
  mem prev_x;
  mem prev_y;
  {coefficients}
  val y = gain * (x {sign} prev_x) + pole * prev_y;
  prev_x = x;
  prev_y = y;
  return y;
}}
fun process(x:real) : real {{ return filter_sample(x, {setting if control else 1.0}); }}
fun noteOn(note:int, velocity:int, channel:int) {{}}
fun noteOff(note:int, channel:int) {{}}
fun controlChange(control:int, value:int, channel:int) {{}}
"""
    return dict(kind=kind, filename=f"{kind}.vult", digest=digest, evidence=evidence,
                control=control, source=source, graph=graph)
