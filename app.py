import argparse
from urllib.parse import parse_qs, unquote, unquote_to_bytes
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
import base64
import hashlib
from io import BytesIO
import json
from mimetypes import guess_type
import re
import subprocess
import sys
import tempfile
from pypdfium2 import PdfiumError
from pdfplumber.utils.exceptions import PdfminerException
from PIL import Image, UnidentifiedImageError

from circuit2dsp import bmc011
from circuit2dsp.wdf import studio_wdf
from circuit2dsp.second_order import SecondOrderPrecisionError, second_order_model
from circuit2dsp.bmc011_scan import read_scan as read_bmc011_scan
from circuit2dsp import stock
from circuit2dsp.circuit_catalog import listed_examples, studio_records
from circuit2vult.triage import page_summary
from circuit2vult.compressor_upload import compressor_artifacts, is_compressor_candidate
from circuit2vult.drive_upload import drive_artifacts, is_drive_candidate
from circuit2vult.kicad import (LEGACY_SCHEMATIC_MESSAGE, KiCadConversionBlocked, KiCadHierarchyRequired, KiCadPortsRequired,
                              inspect_kicad_xml, is_legacy_kicad_schematic,
                              physical_timer_pair_diagnostic, placeholder_value_evidence, read_kicad)
from circuit2vult.kicad_attenuator import inspect_attenuator, project_attenuator
from circuit2vult.kicad_drive import drive_kicad_artifacts
from circuit2vult.kicad_compressor import kicad_compressor_artifacts
from circuit2vult.kicad_hierarchy import inspect_hierarchy_with_coverage
from circuit2vult.kicad_leveler import kicad_leveler_artifacts
from circuit2vult.kicad_timer_pair import timer_pair_kicad_artifacts
from circuit2vult.memory_upload import leveler_artifacts, is_leveler_candidate
from circuit2vult.circuitjs_oscillator import circuitjs_read_only_report, studio_circuitjs_import
from circuit2vult import native_self_sensing_sw
from circuit2vult.synth_upload import is_schmitt_candidate, synth_artifacts
from circuit2vult.timer_pair import is_timer_pair
from circuit2vult.timer_pair_audio import timer_pair_artifacts
from circuit2dsp.circuit_graph import check_model_file_directives, missing_models, parse_netlist, to_netlist
from circuit2dsp.kicad_spice import (is_kicad_style_spice, is_passive_ac_test,
                                   read_passive_ac_test, read_uploaded_netlist)
from circuit2dsp.converter import MONOTRON, ROOT, PdfImportError, analyze, analyze_graph, analyze_netlist, pdf_preview, read_pdf_circuit, studio_netlist
from circuit2dsp.monotron_audit import FIXTURE as MONOTRON_FIXTURE, audit_monotron
from circuit2dsp.scan_terminals import find_opamp_terminals
from circuit2dsp.board_reference import identify
from circuit2dsp.inspection import inspect_drawing
from circuit2dsp.ltspice_asc_inventory import studio_inspection
from scripts.review_raster_rc import open_scan_image, propose_scan, review_image, review as review_raster


def kicad_port_request(headers, digest):
    values = headers.get_all("X-KiCad-Ports", [])
    if not values:
        return None
    if (len(values) != 1 or len(values[0]) > 4096 or not values[0].isascii()
            or re.search(r"%(?![0-9A-Fa-f]{2})", values[0])):
        raise ValueError("Invalid KiCad port selection header.")

    def unique_object(pairs):
        fields = dict(pairs)
        if len(fields) != len(pairs):
            raise ValueError("Duplicate KiCad port selection fields.")
        return fields

    try:
        fields = json.loads(unquote_to_bytes(values[0]).decode("utf-8"), object_pairs_hook=unique_object)
    except (ValueError, RecursionError) as exc:
        raise ValueError("Invalid KiCad port selection header.") from exc
    if (not isinstance(fields, dict) or set(fields) != {"source_sha256", "in", "out", "return"}
            or not all(isinstance(value, str) and len(value) <= 128 for value in fields.values())):
        raise ValueError("Supply the source digest and three exact KiCad net names.")
    if fields.pop("source_sha256") != digest:
        raise ValueError("The KiCad file changed; reopen it before choosing ports.")
    return fields


def kicad_attenuator_request(headers, digest):
    values = headers.get_all("X-KiCad-Attenuator", [])
    if not values:
        return None
    if (len(values) != 1 or len(values[0]) > 1024 or not values[0].isascii()
            or re.search(r"%(?![0-9A-Fa-f]{2})", values[0])):
        raise ValueError("Invalid attenuator model selection.")

    def unique_object(pairs):
        fields = dict(pairs)
        if len(fields) != len(pairs):
            raise ValueError("Duplicate attenuator selection fields.")
        return fields

    try:
        fields = json.loads(unquote_to_bytes(values[0]).decode("utf-8"), object_pairs_hook=unique_object)
    except (ValueError, RecursionError) as exc:
        raise ValueError("Invalid attenuator model selection.") from exc
    if (not isinstance(fields, dict) or set(fields) != {"source_sha256", "input_jack", "load_ohms"}
            or not isinstance(fields["input_jack"], str)
            or not re.fullmatch(r"J[1-9][0-9]{0,3}", fields["input_jack"])
            or type(fields["load_ohms"]) is not int
            or not 1000 <= fields["load_ohms"] <= 100_000_000):
        raise ValueError("Supply the source digest, exact input jack and a whole-number output load.")
    if fields["source_sha256"] != digest:
        raise ValueError("The KiCad file changed; reopen it before applying the attenuator model.")
    return fields


class ConverterHandler(BaseHTTPRequestHandler):
    pdf_examples = {
        "/examples/vector_rc.pdf": ROOT / "examples/vector_rc.pdf",
        "/examples/loaded_rc_multipage.pdf": ROOT / "examples/loaded_rc_multipage.pdf",
        "/examples/series_rlc.pdf": ROOT / "fixtures/kicad/series_rlc.pdf",
        "/examples/sallen_key.pdf": ROOT / "fixtures/kicad/sallen_key.pdf",
        "/examples/high_pass_open_scan.pdf": ROOT / "fixtures/raster/high_pass_open_scan.pdf",
    }

    oscillator_reference = {
        "/references/falstad-oscillator.html": "text/html; charset=utf-8",
        "/references/falstad-oscillator.json": "application/json",
        "/references/falstad_oscillator.vult": "text/plain; charset=utf-8",
    }

    circuit_examples = {"bmc011": bmc011.conversion}
    studio_sources = {
        f"/studio/sources/{item['id']}/{Path(item['source_asset']).name}": ROOT / item["source_asset"]
        for item in studio_records() if not item["source_asset"].startswith("https://")
    }

    @property
    def route(self):
        return self.path.removeprefix("/circuit2vult") if self.path.startswith("/circuit2vult/") else self.path

    def end_headers(self):
        # Conversions and error messages may contain private circuit data.
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        if self.command == "POST":
            self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def do_GET(self):
        if self.path == "/circuit2vult":
            self.send_response(308)
            self.send_header("Location", "/circuit2vult/")
            self.end_headers()
            return
        if self.route in ("/", "/studio", "/circuit-studio.html"):
            self.reply(200, "text/html; charset=utf-8", (ROOT / "web/circuit-studio.html").read_bytes())
            return
        asset = self.route.partition("?")[0]
        if asset == "/source-catalog-filter.js":
            self.reply(200, "text/javascript; charset=utf-8", (ROOT / "web/source-catalog-filter.js").read_bytes())
            return
        if asset == "/source-catalog.html":
            self.reply(200, "text/html; charset=utf-8", (ROOT / "web/source-catalog.html").read_bytes())
            return
        if asset == "/scoped-adder.html":
            self.reply(200, "text/html; charset=utf-8", (ROOT / "web/scoped-adder.html").read_bytes())
            return
        if asset in ("/scoped-adder.js", "/scoped-reference-data.js", "/scoped-adder-kernels.js", "/scoped-adder-runtime.js"):
            self.reply(200, "text/javascript; charset=utf-8", (ROOT / "web" / asset[1:]).read_bytes())
            return
        # Static scoped Attenuverter inventory and source-only ZIP: fixed paths
        # and pinned bytes, never a compiler invocation or uploaded source.
        if asset in ("/scoped-attenuverter.html", "/scoped-attenuverter.js", "/scoped-bus-driver.html", "/scoped-bus-driver.js"):
            mime = "text/html" if asset.endswith(".html") else "text/javascript"
            self.reply(200, mime + "; charset=utf-8", (ROOT / "web" / asset[1:]).read_bytes())
            return
        scoped_assets = {
            "/ideal-balanced-coupling-source.zip": ("a4251f9b59acaeda7073b5971a323ff648dabf356fa5f965c36b3be9e96ba963", "application/zip", "ideal-balanced-coupling-source.zip"),
            "/ideal-balanced-coupling.html": ("11c91e570a1e849082155710aa39aef6990f73105bdfcc78f22a34b72af488bb", "text/html; charset=utf-8", None),
            "/ideal-balanced-coupling.js": ("f24c7680b000d10c30b4a16da8b5973e2ebf438dafd9c5badf976880e102a5f1", "text/javascript; charset=utf-8", None),
            "/ideal-balanced-coupling-kernels.js": ("da1f6fe50dffafd918fa1717a50fcd0b922e5ecc032b2244f01169ca58a56f4e", "text/javascript; charset=utf-8", None),
            "/ideal-balanced-coupling-runtime.js": ("876f36c810ee88550e383ee29646aa2f96057ce9b730dad1a5cdcba5578ae6be", "text/javascript; charset=utf-8", None),
            "/ideal-balanced-coupling-csv.js": ("dd0144bbcb90f3ca28f999d9ef5069bd56308c3677c140a11141bbe1e5961eb2", "text/javascript; charset=utf-8", None),
            "/ideal-loaded-blend-source.zip": ("e50cd26d30f6b0db39652181d7c34b7309e41936ba86c5501a0ddb5aecb173fc", "application/zip", "ideal-loaded-blend-source.zip"),
            "/ideal-loaded-blend.html": ("77eb1e3a654f16b45d9006ff8c6e4f0ee10116242e6b2a638636a438a8bbfcd3", "text/html; charset=utf-8", None),
            "/ideal-loaded-blend.js": ("b4b51f4c7639fe94056adebf69f24f3faa5edc1826214c106ded6388289b03b2", "text/javascript; charset=utf-8", None),
            "/ideal-loaded-blend-kernel.js": ("0f71c11cdd957dd561d49d3170bab04056bb6bffcfe4b1bbfc25f3567d2b85d4", "text/javascript; charset=utf-8", None),
            "/ideal-loaded-blend-runtime.js": ("f4af6602e04ebc27221281e76282b0a30deb8a40599d3be9138748ced456b812", "text/javascript; charset=utf-8", None),
            "/ideal-loaded-blend-csv.js": ("a7756eb4d5485a760282f1a0a215b6c54e61893736a829d698de6511c68d3e98", "text/javascript; charset=utf-8", None),
            "/scoped-bus-driver-kernels.js": ("a34c1ca7c193999b0f1c8fce2775bb9f833d7ea724448f9b0565077e31b942af", "text/javascript; charset=utf-8", None),
            "/scoped-bus-driver-runtime.js": ("f73638cdc9469f0b9cbdf67a40543c1b167f6d047ed200895f945f64a3b8cd88", "text/javascript; charset=utf-8", None),
            "/scoped-bus-driver-runtime-evidence.js": ("ccb7644d932f66f55433d91326291b99c85a3ec7d285ecf29dc3adc4e73cc05d", "text/javascript; charset=utf-8", None),
            "/scoped-bus-driver-data.js": ("efbd85fa566e5c8467a870b51e521c9d9aee8a6c743b9cb6fb8f3f9c2dc7470f", "text/javascript; charset=utf-8", None),
            "/scoped-bus-driver-sources.zip": ("239900d0ce0a3dd671d132d613ad12e99a59b922e889f724a7f1822e038de681", "application/zip", "scoped-bus-driver-sources.zip"),
            "/scoped-attenuverter-data.js": ("fca9847fb6bb5532e8e0cc8e55f28017bca6f30b68c5007241c7e6bbca2c0c67", "text/javascript; charset=utf-8", None),
            "/scoped-attenuverter-sources.zip": ("0f06435386b2880e1865f6bfdbf314234209fac83fa25893edef4beabd3346f4", "application/zip", "scoped-attenuverter-sources.zip"),
            "/scoped-attenuverter-kernels.js": ("312445ca08392f1402db133e0db6a6947b7c4b0a795aa895f709597e0fb87768", "text/javascript; charset=utf-8", None),
            "/scoped-attenuverter-runtime.js": ("53e57b261749de8b583b49a3fb8624e11f337074ce07776ffcf06de32137da51", "text/javascript; charset=utf-8", None),
            "/scoped-signal-csv.js": ("390ebc58783da0302f1e550cbf7f277c7b0451d7ab8f707b5604dd1f84582c26", "text/javascript; charset=utf-8", None),
            "/scoped-attenuverter-runtime-evidence.js": ("c5e379029db00ce9792dc7d6e4c104a979b309e4f3da4fbd22cee5b9f6c379ba", "text/javascript; charset=utf-8", None),
        }
        if asset in scoped_assets:
            expected, mime, filename = scoped_assets[asset]
            try:
                data = (ROOT / "web" / asset[1:]).read_bytes()
                if hashlib.sha256(data).hexdigest() != expected:
                    raise ValueError("Scoped asset differs.")
            except (OSError, ValueError):
                self.reply_json(503, {"error": "Scoped reference evidence is unavailable."})
                return
            self.reply(200, mime, data, filename)
            return
        if asset == "/harald-710a.html":
            self.reply(200, "text/html; charset=utf-8", (ROOT / "web/harald-710a.html").read_bytes())
            return
        if asset == "/stock-skill.md":
            skill = ROOT / "skills/circuit2dsp-stock/SKILL.md"
            self.reply(200, "text/markdown; charset=utf-8", skill.read_bytes(), "SKILL.md")
            return
        if asset in ("/studio.css", "/stock.js", "/live.js", "/live-kernels.js", "/audit.js", "/music.js", "/drawing-editor.js", "/music-worklet.js", "/performance.js", "/dsp-core.js", "/library.js", "/source-completeness.js", "/harald-710a-model.js", "/inspection.js", "/ac-review.js", "/instruments.js", "/comparison.js", "/compressor-wav.js", "/drive-wav-client.js", "/drive-wav-worker.js", "/schmitt-keys.js"):
            mime = "text/css" if asset.endswith(".css") else "text/javascript"
            self.reply(200, mime + "; charset=utf-8", (ROOT / "web" / asset[1:]).read_bytes())
            return
        if self.route == "/studio/circuits":
            self.reply_json(200, [item for item in listed_examples() if item["id"] in self.circuit_examples])
            return
        # Read-only fixed scoped references are separate from playable/validated
        # examples. No uploaded circuit, compiler invocation or capture here.
        if self.route == "/studio/scoped-profiles":
            from scripts.export_scoped_adder_source import profiles
            try:
                self.reply_json(200, profiles())
            except (ValueError, OSError):
                self.reply_json(503, {"error": "Scoped reference evidence is unavailable."})
            return
        if self.route.startswith("/studio/scoped-profiles/"):
            from scripts.export_scoped_adder_source import archive, parse_profile
            suffix = self.route.removeprefix("/studio/scoped-profiles/")
            if not suffix.endswith("/source.zip"):
                self.send_error(404)
                return
            identifier = suffix.removesuffix("/source.zip")
            try:
                parse_profile(identifier)
            except ValueError:
                self.send_error(404)
                return
            try:
                data = archive(identifier)
            except (ValueError, OSError):
                self.reply_json(503, {"error": "Scoped reference evidence is unavailable."})
                return
            self.reply(200, "application/zip", data, identifier + "-source.zip")
            return
        if self.route in self.studio_sources:
            source = self.studio_sources[self.route]
            mime = guess_type(source.name)[0] or "text/plain; charset=utf-8"
            self.reply(200, mime, source.read_bytes())
            return
        if self.route.startswith("/studio/circuits/"):
            build_example = self.circuit_examples.get(self.route.removeprefix("/studio/circuits/"))
            if build_example is None:
                self.send_error(404)
            else:
                self.reply_circuit_example(build_example)
            return
        if self.route in ("/studio/monotron-audit", "/studio/monotron-audit?case=open"):
            try:
                audit = audit_monotron(open_wire=self.route.endswith("?case=open"))
            except FileNotFoundError:
                self.reply(503, "text/plain", b"Run python scripts/prepare_reference.py to prepare the Monotron audit.")
                return
            self.reply(200, "application/json", json.dumps(audit).encode())
            return
        if self.route == "/studio/monotron-crop":
            crop = ROOT / "fixtures/monotron/r71-c21.png"
            try:
                image = crop.read_bytes()
            except FileNotFoundError:
                self.reply(503, "text/plain", b"Run python scripts/prepare_reference.py to prepare the Monotron audit.")
                return
            self.reply(200, "image/png", image)
            return
        if self.route in self.pdf_examples:
            example = self.pdf_examples[self.route]
            self.reply(200, "application/pdf", example.read_bytes(), example.name)
            return
        if self.route == "/workbench":
            self.reply(200, "text/html; charset=utf-8", (ROOT / "web/workbench.html").read_bytes())
            return
        if self.route == "/references/poc-00":
            self.reply(200, "text/html; charset=utf-8", (ROOT / "web/monotron.html").read_bytes())
            return
        if self.route in ("/references/poc-01", "/references/poc-01.css", "/references/poc-01.js"):
            file, mime = {
                "/references/poc-01": ("poc-01.html", "text/html"),
                "/references/poc-01.css": ("poc-01.css", "text/css"),
                "/references/poc-01.js": ("poc-01.js", "text/javascript"),
            }[self.route]
            self.reply(200, mime + "; charset=utf-8", (ROOT / "web" / "references" / file).read_bytes())
            return
        if self.route in self.oscillator_reference:
            asset = ROOT / "web" / self.route.lstrip("/")
            self.reply(200, self.oscillator_reference[self.route], asset.read_bytes())
            return
        self.send_error(404)

    def reply(self, status, mime, body, filename=None):
        try:
            self.send_response(status)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(body)))
            if filename:
                self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
            self.end_headers()
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            # The browser can cancel an inspection or leave before we reply.
            self.close_connection = True

    def reply_json(self, status, payload):
        self.reply(status, "application/json", json.dumps(payload).encode())

    def page_preview(self, pdf, page):
        bounds, png = pdf_preview(pdf, page)
        return {"bounds": bounds, "page": page, "png": base64.b64encode(png).decode("ascii")}

    def reply_circuit_example(self, build_example, netlist=None):
        try:
            result = build_example(include_audio=True)
            if netlist is not None:
                result.update(netlist=netlist, scan_topology="matched_nominal_signal_diagram")
                result["card"]["netlist_sha256"] = hashlib.sha256(netlist.encode()).hexdigest()
        except FileNotFoundError:
            self.reply(503, "text/plain", b"Install Node.js and the locked Vult compiler with npm ci.")
        except subprocess.SubprocessError:
            self.reply(500, "text/plain", b"Model generation failed.")
        else:
            self.reply_json(200, result)

    def reply_kicad_blocked(self, data, topology, exc, *, disconnected=False):
        result = {
            "native_topology": topology,
            "message": "KiCad topology read. The previous circuit remains active. "
                       + str(exc),
        }
        if isinstance(exc, KiCadConversionBlocked):
            timer_issue = physical_timer_pair_diagnostic(data, exc)
            if timer_issue is None:
                issue = exc.diagnostic
                result["message"] += " " + issue["next_step"]
                evidence = placeholder_value_evidence(data, exc)
                if evidence:
                    issue = {**issue, **evidence}
                    examples = ", ".join(f"{part['reference']}={part['literal']}"
                                         for part in evidence["placeholder_values"])
                    supplemental = evidence["placeholder_value_count"] - len(evidence["placeholder_values"])
                    result["message"] += f" Bare stock labels in this XML: {examples}"
                    result["message"] += f" and {supplemental} more." if supplemental else "."
                    result["message"] += (
                        " Verify these values in the source schematic or BOM. "
                        "Other component models may still block conversion."
                    )
                result["native_diagnostic"] = issue
            else:
                result["native_diagnostic"] = timer_issue
                result["message"] = (
                    "KiCad topology read. The previous circuit remains active. "
                    f"{timer_issue['detail']} {timer_issue['next_step']} "
                    f"First projection error: {exc}"
                )
        if disconnected:
            result["message"] += (" No two pin contacts share a net in this KiCad export. Verify the schematic "
                                  "wiring and matching symbol libraries, then export XML again. "
                                  "No DSP model was generated.")
        self.reply_json(200, result)

    def reply_graph(self, graph, pdf=None, pages=None, *, native_topology=None, precision_error=None):
        payload = {"graph": graph, "netlist": to_netlist(graph), "pages": pages or []}
        if native_topology is not None:
            payload["native_topology"] = native_topology
        reason = missing_models(graph)
        parts = graph["components"]
        # Avoid running the general passive solver on an arbitrary sized
        # graph just to check the specific three-component biquad.
        small_rlc = len(parts) == 3 and {part["kind"] for part in parts} == {"r", "l", "c"}
        # Native KiCad feedback has already been checked during graph projection.
        needs_model_check = any(
            part["kind"] == "d" or (part["kind"] == "o" and native_topology is None)
            for part in parts
        )
        if not reason and precision_error is None and (needs_model_check or small_rlc):
            try:
                if small_rlc:
                    second_order_model(graph)
                else:
                    analyze_graph(graph, None)
            except SecondOrderPrecisionError as exc:
                precision_error = exc
            except ValueError as exc:
                if needs_model_check:
                    reason = str(exc)
        if precision_error is not None:
            reason = str(precision_error)
            payload.pop("netlist")
            payload["diagnostic"] = {
                "code": "second_order_target_precision", "stage": "export_stability",
            }
        if reason:
            payload["message"] = reason + " The previous circuit remains active. Download the recognized graph for inspection."
        origin = graph["components"][0]["origin"]
        if pdf is not None and origin["kind"] == "pdf_vector":
            payload["preview"] = self.page_preview(pdf, origin["page"])
        self.reply_json(200, payload)

    def reply_pdf_error(self, pdf, error):
        if self.headers.get("X-PDF-Intake") != "1":
            self.reply(422, "text/plain; charset=utf-8", str(error).encode())
            return
        payload = {"message": str(error), "pages": error.pages}
        review_page = next((page["page"] for page in error.pages if page["image_objects"]), None)
        if review_page is not None:
            # A renderer error must not hide the classification or import error.
            try:
                payload["review"] = self.page_preview(pdf, review_page)
                payload["review"]["pdf_sha256"] = hashlib.sha256(pdf.read_bytes()).hexdigest()
                if len(error.pages) == 1 and error.pages[0]["kind"] == "raster":
                    try:
                        image = review_image(pdf, payload["review"])
                    except (PdfiumError, ValueError):
                        pass
                    else:
                        payload["review"]["image_size"] = list(image.size)
            except (PdfiumError, ValueError):
                pass
        self.reply_json(422, payload)

    def reply_scan_terminals(self, data):
        page = int(self.headers.get("X-Scan-Page", "1"))
        if not 1 <= page <= 20:
            raise ValueError("Select a scan page from 1 to 20.")
        try:
            if data.startswith(b"%PDF"):
                _, data = pdf_preview(BytesIO(data), page)
            elif page != 1:
                raise ValueError("Images have only one page.")
            with Image.open(BytesIO(data)) as image:
                if image.width * image.height > 12_000_000:
                    raise ValueError("Use a scan of up to 12 megapixels.")
                symbols = find_opamp_terminals(image)
        except ImportError:
            self.reply(503, "text/plain", b"Install requirements-review.txt to find scan terminals.")
            return
        except (IndexError, UnidentifiedImageError, Image.DecompressionBombError, PdfiumError, PdfminerException, OSError) as exc:
            raise ValueError("Unreadable scan or PDF page.") from exc
        self.reply_json(200, {"status": "needs_review", "page": page, "symbols": symbols})

    def reply_scan_intake(self, path, data):
        image = open_scan_image(path)
        if self.route == "/circuit-graph" and self.headers.get("X-PDF-Intake") == "1":
            match = identify(image, data)
            if match:
                self.reply_json(200, match)
                return
        message = "Image-based schematic content needs review. For a board photo, use the schematic or a verified netlist."
        if self.headers.get("X-PDF-Intake") != "1":
            self.reply(422, "text/plain; charset=utf-8", message.encode())
            return
        preview = BytesIO()
        image.save(preview, format="PNG")
        # The existing review protocol hashes the original upload for both PDFs and images.
        self.reply_json(422, {
            "message": message,
            "pages": [page_summary(1, vectors=0, images=1, text="")],
            "review": {"page": 1, "pdf_sha256": hashlib.sha256(data).hexdigest(),
                       "image_size": image.size, "png": base64.b64encode(preview.getvalue()).decode("ascii")},
        })

    def reply_ac(self, data):
        # A UTF-8 review followed by the original file. Never accept a client netlist or source.
        # Hosted requests retain Content-Type through the Worker. Older direct
        # clients send the same byte count in a separate header.
        sizes = self.headers.get_all("X-Review-Bytes", [])
        if self.headers.get_content_type() == "application/octet-stream":
            sizes.extend(v for k, v in self.headers.get_params()[1:] if k == "review-bytes")
        if len(sizes) != 1 or not isinstance(sizes[0], str) or not sizes[0].isascii() or not sizes[0].isdigit():
            raise ValueError("Supply one AC review byte count.")
        split = int(sizes[0])
        if not (0 < split <= 65536 and 0 < len(data) - split <= 10 * 1024 * 1024):
            raise ValueError("Send a review up to 64 KiB and the original drawing up to 10 MiB.")
        try:
            review = json.loads(data[:split])
        except (ValueError, RecursionError) as exc:
            raise ValueError("Supply a valid JSON review.") from exc
        drawing = data[split:]
        if (
            not isinstance(review, dict)
            or review.get("confirmed") is not True
            or review.get("sha256") != hashlib.sha256(drawing).hexdigest()
            or type(review.get("page")) is not int
        ):
            raise ValueError("Confirm the review for this drawing and page.")
        # Keep the native ngspice state separate for each validation.
        with tempfile.TemporaryDirectory() as work:
            image, packet = Path(work) / "drawing", Path(work) / "review.json"
            image.write_bytes(drawing)
            packet.write_bytes(data[:split])
            try:
                result = subprocess.run(
                    [sys.executable, ROOT / "scripts/review_ac.py", image, packet, "--json-errors"],
                    capture_output=True, timeout=60,
                )
            except subprocess.TimeoutExpired:
                self.reply(503, "text/plain", b"AC validation timed out. Try a smaller drawing.")
                return
        if result.returncode == 2 and result.stdout:
            raise ValueError(json.loads(result.stdout)["error"][:300])
        if result.returncode:
            self.reply(
                503, "text/plain",
                b"AC validation unavailable. Check the drawing, ngspice and Vult installation.",
            )
            return
        self.reply(200, "application/json", result.stdout)

    def do_POST(self):
        route, _, query = self.route.partition("?")
        if (query and route != "/schematic-review") or route not in (
            "/convert", "/analyze", "/wdf", "/netlist", "/circuit-graph", "/raster-export", "/raster-proposal",
            "/scan-terminals", "/schematic-review", "/schematic-ac", "/stock", "/stock-photo", "/stock-part"
        ):
            self.send_error(404)
            return
        try:
            size = int(self.headers.get("Content-Length", "0"))
            limit = 10 * 1024 * 1024 + (65536 if route == "/schematic-ac" else 0)
            if route == "/stock" and size > 65536:
                raise ValueError("Use a list up to 64 KB.")
            if not 0 < size <= limit:
                self.reply(413, "text/plain", "Upload a file of up to 10 MB.".encode())
                return
            data = self.rfile.read(size)
            if route == "/stock":
                self.reply_json(200, stock.plan(data.decode("utf-8")))
                return
            if route == "/stock-part":
                mode = self.headers.get("X-Part-Type", "")
                self.reply_json(200, stock.identify_part(data, mode))
                return
            if route == "/stock-photo":
                self.reply_json(200, {"draft": stock.read_photo(data)})
                return
            if route in ("/circuit-graph", "/convert", "/analyze", "/netlist") and is_legacy_kicad_schematic(data):
                self.reply_json(415, {"message": LEGACY_SCHEMATIC_MESSAGE})
                return
            mime = self.headers.get_content_type()
            if mime == "application/vnd.ltspice.asc":
                if route != "/circuit-graph":
                    raise ValueError("LTspice .asc drawings are inspection only, not DSP or netlist inputs.")
                self.reply_json(200, studio_inspection(data))
                return
            if route == "/wdf":
                if len(data) > 8192:
                    raise ValueError("Use a fixed passive netlist up to 8 KB.")
                if is_kicad_style_spice(data) or is_passive_ac_test(data):
                    raise ValueError("Import the passive SPICE file into Studio before exporting WDF.")
                self.reply_json(200, studio_wdf(parse_netlist(data.decode("utf-8"))))
                return
            if route == "/schematic-ac":
                self.reply_ac(data)
                return
            if route == "/schematic-review":
                try:
                    selection = parse_qs(query, max_num_fields=1, strict_parsing=True)
                    report = inspect_drawing(data, int(selection.get("page", ["1"])[0]))
                except (ImportError, FileNotFoundError):
                    self.reply(503, "text/plain", b"Install OpenCV and Tesseract for image inspection.")
                    return
                except (PdfiumError, PdfminerException, Image.DecompressionBombError, OSError, IndexError) as exc:
                    raise ValueError("Use a readable schematic PDF, PNG, JPEG or still GIF.") from exc
                except subprocess.SubprocessError as exc:
                    raise ValueError("OCR failed. Try a smaller, clearer drawing.") from exc
                self.reply_json(200, report)
                return
            if self.route == "/scan-terminals":
                self.reply_scan_terminals(data)
                return
            if mime in {"application/vnd.circuitjs.ctz", "application/vnd.circuitjs.text"}:
                if route != "/circuit-graph":
                    raise ValueError("Open the CircuitJS drawing in Studio before exporting DSP.")
                passive_graph, artifacts = studio_circuitjs_import(
                    data, compressed=mime == "application/vnd.circuitjs.ctz")
                if passive_graph is not None:
                    self.reply_graph(passive_graph)
                else:
                    self.reply_json(200, artifacts)
                return
            is_native = mime == "application/vnd.kicad.netlist+xml"
            if is_native and route != "/circuit-graph":
                raise ValueError("Open the KiCad XML netlist in Studio (/circuit-graph) before exporting DSP.")
            if self.headers.get_all("X-KiCad-Attenuator") and not is_native:
                raise ValueError("Attenuator model selection requires the original native KiCad XML.")
            if is_native:
                try:
                    topology = inspect_kicad_xml(data)
                except KiCadHierarchyRequired as exc:
                    if any(self.headers.get_all(name) for name in
                           ("X-KiCad-Ports", "X-KiCad-Attenuator")):
                        raise ValueError("Hierarchical KiCad XML supports inspection only, not model selection.") from exc
                    try:
                        evidence, coverage = inspect_hierarchy_with_coverage(data)
                    except ValueError as issue:
                        raise ValueError(f"{exc} Hierarchy inspection refused: {issue}") from issue
                    sheets = len(evidence["sheets"])
                    cross = sum(net["cross_instance"] for net in evidence["nets"])
                    populated = {part["sheet_id"] for part in evidence["component_instances"]}
                    empty_children = sum(sheet["id"] != "/" and sheet["id"] not in populated
                                         for sheet in evidence["sheets"])
                    completeness = ""
                    if empty_children:
                        noun = "child sheet has" if empty_children == 1 else "child sheets have"
                        completeness = (f"{empty_children} declared {noun} no components in this export. "
                                        "If that is unexpected, open the full project with all child schematic "
                                        "files and export again. ")
                    missing = len(coverage["absent_declared_contacts"])
                    if missing:
                        completeness += (f"{missing} declared pin contacts are absent from net rows. "
                                         "No connection or no-connect is inferred. ")
                    self.reply_json(200, {
                        "native_topology": {
                            "scope": evidence["scope"], "source_sha256": evidence["source_sha256"],
                            "sheets": sheets, "components": evidence["components"],
                            "nets": evidence["net_count"], "pin_contacts": evidence["pin_contacts"],
                            "cross_instance_net_count": cross,
                            "declared_pin_contacts": coverage["declared_contact_count"],
                            "absent_declared_pin_contacts": missing,
                            "original_inventory_verified": False,
                        },
                        "message": f"KiCad hierarchy inspected: {sheets} sheets, {cross} cross-sheet nets. "
                                   f"{completeness}Original source file inventory is not verified by XML inspection. "
                                   "No DSP model was generated. The previous circuit remains active.",
                    })
                    return
                digest = hashlib.sha256(data).hexdigest()
                topology["source_sha256"] = digest
                port_bindings = kicad_port_request(self.headers, digest)
                model_request = kicad_attenuator_request(self.headers, digest)
                if model_request is not None and port_bindings is not None:
                    raise ValueError("Do not combine generic ports and attenuator model selection.")
                if (model_request is None and port_bindings is None
                        and topology["nets"] == topology["pin_contacts"]):
                    # Retain any more precise diagnostic from the pure reader.
                    # Do not try typed models or project a graph on this path.
                    try:
                        read_kicad(data)
                    except ValueError as exc:
                        self.reply_kicad_blocked(data, topology, exc, disconnected=True)
                    else:
                        self.reply_kicad_blocked(data, topology, ValueError("Open KiCad circuit."),
                                                 disconnected=True)
                    return
                try:
                    attenuator = inspect_attenuator(data)
                except ValueError as exc:
                    if model_request is not None:
                        raise ValueError(f"Unsupported two-jack attenuator: {exc}") from exc
                    self.reply_json(200, {
                        "native_topology": topology,
                        "message": "KiCad topology read. The previous circuit remains active. "
                                   f"Unsupported two-jack attenuator: {exc}",
                    })
                    return
                if model_request is not None:
                    if attenuator is None:
                        raise ValueError("The uploaded circuit is not a verified two-jack attenuator.")
                    graph, model = project_attenuator(attenuator, model_request["input_jack"],
                                                      model_request["load_ohms"])
                    netlist = to_netlist(graph)
                    source = analyze_graph(graph, digest)["source"]
                    model["netlist_sha256"] = hashlib.sha256(netlist.encode()).hexdigest()
                    model["vult_sha256"] = hashlib.sha256(source.encode()).hexdigest()
                    self.reply_json(200, {"graph": graph, "netlist": netlist, "vult": source, "pages": [],
                                          "native_topology": topology, "native_attenuator": attenuator,
                                          "attenuator_model": model})
                    return
                if attenuator is not None:
                    self.reply_json(200, {
                        "native_topology": topology,
                        "native_attenuator": attenuator,
                        "message": "Two-jack attenuator topology verified. "
                                   "An input direction and output load are required for a model. "
                                   "No audio model was generated; the previous circuit remains active.",
                    })
                    return
                try:
                    compressor = kicad_compressor_artifacts(data, topology=topology, manual_ports=port_bindings is not None)
                except ValueError as exc:
                    raise ValueError(f"Unsupported KiCad compressor: {exc}") from exc
                if compressor is not None:
                    self.reply_json(200, compressor)
                    return
                try:
                    leveler = kicad_leveler_artifacts(data, topology=topology, manual_ports=port_bindings is not None)
                except ValueError as exc:
                    raise ValueError(f"Unsupported KiCad leveler: {exc}") from exc
                if leveler is not None:
                    self.reply_json(200, leveler)
                    return
                try:
                    pair = None if port_bindings is not None else timer_pair_kicad_artifacts(data, topology=topology)
                except ValueError as exc:
                    raise ValueError(f"Unsupported KiCad two-timer oscillator: {exc}") from exc
                if pair is not None:
                    self.reply_json(200, pair)
                    return
                try:
                    generated = None if port_bindings is not None else drive_kicad_artifacts(data, topology=topology)
                    if generated is not None:
                        self.reply_json(200, generated)
                        return
                    graph = read_kicad(data, port_bindings=port_bindings)
                    analyze_graph(graph, digest)
                except SecondOrderPrecisionError as exc:
                    self.reply_graph(graph, native_topology=topology, precision_error=exc)
                    return
                except KiCadPortsRequired as exc:
                    self.reply_json(200, {
                        "native_topology": topology,
                        "port_binding_required": {"nets": exc.choices, "suggested": exc.suggested},
                    })
                    return
                except ValueError as exc:
                    self.reply_kicad_blocked(data, topology, exc)
                else:
                    self.reply_graph(graph, native_topology=topology)
                return
            # A raw CAD file is not a PDF just because its MIME is unknown.
            # PDF readers may accept a file header after a short preamble.
            pdf_input = b"%PDF-" in data[:1024]
            image_suffix = None if pdf_input else {"image/png": ".png", "image/jpeg": ".jpg", "image/gif": ".gif"}.get(mime)
            if self.route == "/circuit-graph" and image_suffix in (".png", ".jpg"):
                netlist = read_bmc011_scan(data)
                if netlist:
                    self.reply_circuit_example(bmc011.conversion, netlist=netlist)
                    return
            markdown = mime in ("text/markdown", "text/x-markdown")
            text_input = not pdf_input and (mime == "text/plain" or markdown)
            if route in ("/circuit-graph", "/convert", "/analyze", "/netlist") and not (
                pdf_input or image_suffix or text_input
            ):
                self.reply_json(415, {"message": (
                    "Unsupported circuit file format. For a native CAD schematic, export or print it to PDF "
                    "or supply a supported SPICE netlist. KiCad users can also export a KiCad XML netlist."
                )})
                return
            if (route in ("/circuit-graph", "/convert", "/netlist", "/analyze") and text_input
                    and not markdown and native_self_sensing_sw.is_candidate(data)):
                if route != "/circuit-graph":
                    raise ValueError("A native self-sensing switch is inspection-only; no DSP export is available.")
                report = native_self_sensing_sw.inspect(data)
                self.reply_json(200, {
                    "kind": "native_self_sensing_switch_inspection",
                    "native_switch_inspection": report,
                    "message": ("Self-sensing switch inspected. Timings are ideal estimates; "
                                "no simulation or DSP export was run. The previous circuit remains active.")
                })
                return
            if text_input and not markdown and route in ("/circuit-graph", "/convert", "/analyze", "/netlist"):
                inspection = circuitjs_read_only_report(data)
                if inspection is not None:
                    if route != "/circuit-graph":
                        raise ValueError("This CircuitJS drawing is inspection only; no DSP export is available.")
                    self.reply_json(200, inspection)
                    return
            if route == "/circuit-graph" and text_input and not markdown:
                check_model_file_directives(data)
            if text_input and not markdown and is_passive_ac_test(data):
                if route != "/circuit-graph":
                    raise ValueError("Open the passive AC test deck in Studio before exporting DSP.")
                graph = read_passive_ac_test(data)
                try:
                    analyze_graph(graph, graph["native_spice"]["source_sha256"])
                except SecondOrderPrecisionError as exc:
                    self.reply_graph(graph, precision_error=exc)
                else:
                    self.reply_graph(graph)
                return
            # A qualified behavioral leveler can have the same KiCad title as
            # the passive grammar. Only the typed leveler compiler may accept it.
            if route == "/circuit-graph" and text_input and not markdown and is_leveler_candidate(data):
                try:
                    result = leveler_artifacts(data)
                except ValueError as exc:
                    raise ValueError(f"Unsupported two-reservoir leveler: {exc}") from exc
                self.reply_json(200, result)
                return
            if route == "/circuit-graph" and text_input and not markdown and is_kicad_style_spice(data):
                graph = read_uploaded_netlist(data)
                try:
                    analyze_graph(graph, graph["native_spice"]["source_sha256"])
                except SecondOrderPrecisionError as exc:
                    self.reply_graph(graph, precision_error=exc)
                else:
                    self.reply_graph(graph)
                return
            if route == "/circuit-graph" and text_input and not markdown and is_compressor_candidate(data):
                try:
                    result = compressor_artifacts(data)
                except ValueError as exc:
                    raise ValueError(f"Unsupported compressor: {exc}") from exc
                self.reply_json(200, result)
                return
            if route == "/circuit-graph" and text_input and not markdown and is_timer_pair(data):
                try:
                    result = timer_pair_artifacts(data)
                except ValueError as exc:
                    raise ValueError(f"Unsupported two-timer oscillator: {exc}") from exc
                self.reply_json(200, result)
                return
            if route == "/circuit-graph" and text_input and not markdown and is_schmitt_candidate(data):
                try:
                    result = synth_artifacts(data)
                except ValueError as exc:
                    raise ValueError(f"Unsupported Schmitt oscillator: {exc}") from exc
                self.reply_json(200, result)
                return
            if route == "/circuit-graph" and text_input and not markdown and is_drive_candidate(data):
                try:
                    result = drive_artifacts(data)
                except ValueError as exc:
                    raise ValueError(f"Unsupported diode drive: {exc}") from exc
                self.reply_json(200, result)
                return
            if text_input and self.route in ("/circuit-graph", "/netlist"):
                graph = read_uploaded_netlist(data, markdown=markdown)
                if self.route == "/netlist":
                    self.reply(200, "text/plain; charset=utf-8", to_netlist(graph).encode())
                else:
                    self.reply_graph(graph)
                return
            if self.route in ("/convert", "/analyze", "/netlist", "/circuit-graph") and hashlib.sha256(data).hexdigest() == bmc011.PDF_SHA256:
                if self.route in ("/analyze", "/circuit-graph"):
                    self.reply_circuit_example(bmc011.conversion)
                else:
                    result = bmc011.conversion()
                    key = "source" if self.route == "/convert" else "netlist"
                    name = result["filename"] if key == "source" else result["netlist_filename"]
                    self.reply(200, "text/plain; charset=utf-8", result[key].encode(), name)
                return
            with tempfile.TemporaryDirectory() as work:
                pdf = Path(work) / ("input" + (image_suffix or ".pdf"))
                pdf.write_bytes(data)
                if image_suffix and self.route not in ("/raster-export", "/raster-proposal"):
                    self.reply_scan_intake(pdf, data)
                    return
                if self.route in ("/raster-export", "/raster-proposal"):
                    try:
                        encoded = self.headers.get("X-Raster-Review", "")
                        if len(encoded) > 16000:
                            raise ValueError("The scan review is too large.")
                        annotation = json.loads(unquote(encoded))
                        if self.route == "/raster-proposal":
                            self.reply_json(200, propose_scan(pdf, annotation))
                            return
                        if annotation.get("confirmed") is not True:
                            raise ValueError("Confirm the scan review before exporting.")
                        netlist, source = review_raster(pdf, annotation)
                        if self.headers.get("Accept") == "application/json":
                            self.reply_json(200, {"netlist": netlist, "source": source})
                            return
                    except (ImportError, FileNotFoundError):
                        self.reply(503, "text/plain", b"Install local OpenCV and Tesseract to generate scan proposals.")
                        return
                    except (AttributeError, KeyError, TypeError, PdfiumError) as exc:
                        raise ValueError("Invalid scan review or unreadable PDF.") from exc
                    self.reply(200, "text/plain; charset=utf-8", source.encode(), "reviewed_rc.vult")
                    return
                if self.route == "/circuit-graph":
                    if hashlib.sha256(data).hexdigest() == MONOTRON:
                        self.reply(409, "text/plain", b"Open the Monotron branch audit.")
                    else:
                        preview = pdf if self.headers.get("X-Circuit-Preview") == "1" else None
                        try:
                            graph, _, pages = read_pdf_circuit(pdf)
                        except PdfImportError as exc:
                            scan = len(exc.pages) == 1 and exc.pages[0]["kind"] == "raster"
                            netlist = read_bmc011_scan(data) if scan else None
                            if netlist:
                                self.reply_circuit_example(bmc011.conversion, netlist=netlist)
                            else:
                                self.reply_pdf_error(pdf, exc)
                            return
                        self.reply_graph(graph, preview, pages)
                    return
                if self.route == "/netlist":
                    netlist = studio_netlist(pdf)
                    if netlist is None:
                        self.reply(409, "text/plain", b"The Monotron pin graph is incomplete. Open /workbench to inspect the extraction evidence.")
                        return
                    self.reply(200, "text/plain; charset=utf-8", netlist.encode())
                    return
                try:
                    if text_input:
                        setting = float(self.headers.get("X-Resistance-Fraction", "1"))
                        result = analyze_netlist(data, markdown=markdown, setting=setting)
                    else:
                        result = analyze(pdf)
                except PdfImportError as exc:
                    self.reply_pdf_error(pdf, exc)
                    return
                if self.route == "/analyze":
                    if result["kind"] != "reference":
                        compiler = ROOT / "node_modules/.bin/vultc"
                        if not compiler.is_file():
                            self.reply(503, "text/plain", b"Install the locked Vult compiler with npm ci.")
                            return
                        model = Path(work) / "Circuit.vult"
                        model.write_text(result["source"])
                        kernel = subprocess.check_output([compiler, "-jscode", model], text=True, timeout=15)
                        if "this.Circuit_filter_sample = function(" not in kernel:
                            raise ValueError("The browser compiler could not build this model.")
                        if result["kind"] == "diode_network":
                            kernel = "this.abs = Math.abs; this.exp = Math.exp;\n" + kernel
                        result["kernel"] = kernel
                    self.reply_json(200, result)
                    return
                name, code = result["filename"], result["source"]
            self.reply(200, "text/plain; charset=utf-8", code.encode(), name)
        except SecondOrderPrecisionError as exc:
            if self.headers.get("Accept") == "application/json":
                self.reply_json(422, {"message": str(exc), "diagnostic": {
                    "code": "second_order_target_precision", "stage": "export_stability",
                }})
            else:
                self.reply(422, "text/plain; charset=utf-8", str(exc).encode())
        except ValueError as exc:
            self.reply(422, "text/plain; charset=utf-8", str(exc).encode())
        except subprocess.SubprocessError:
            self.reply(500, "text/plain", "Model generation failed.".encode())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run the local Circuit2DSP service.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=3000)
    args = parser.parse_args()
    with HTTPServer((args.host, args.port), ConverterHandler) as server:
        print(f"Circuit2DSP is listening on http://{args.host}:{server.server_port}/", flush=True)
        server.serve_forever()
