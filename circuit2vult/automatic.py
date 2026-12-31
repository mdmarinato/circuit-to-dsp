"""Generate an auditable circuit and publish only measured Vult exports."""

import json
from fractions import Fraction
from hashlib import sha256
import re
import shutil
import stat
import subprocess
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

from circuit2dsp.circuit_graph import SCALE, parse_text_netlist, to_netlist
from circuit2dsp.converter import PdfImportError, analyze_graph, read_pdf_circuit
from circuit2dsp.kicad_spice import is_kicad_style_spice, read_kicad_style_spice
from circuit2vult.kicad import export_xml, read_kicad
from circuit2vult.kicad_attenuator import inspect_attenuator, project_attenuator
from circuit2vult.validate import UnverifiedBlock, check_netlist, compare_filter
from scripts.review_raster_rc import RASTER_IMAGE_FORMATS, propose_scan


def read_components(data):
    if is_kicad_style_spice(data):
        return read_kicad_style_spice(data)
    text = data.decode("utf-8-sig")
    check_netlist(text)
    return parse_text_netlist(text)


def read_design(path, data):
    suffix = path.suffix.lower()
    if suffix == ".kicad_sch":
        return read_kicad(export_xml(data)), "kicad"
    if suffix == ".xml":
        return read_kicad(data), "kicad_xml"
    format_name = "kicad_style_spice" if is_kicad_style_spice(data) else "netlist"
    return read_components(data), format_name


def read_graph(path, data, digest):
    if path.suffix.lower() == ".pdf":
        try:
            graph, statements, _ = read_pdf_circuit(BytesIO(data))
        except PdfImportError as exc:
            if len(exc.pages) != 1 or exc.pages[0]["kind"] != "raster":
                raise
        else:
            check_netlist(statements)
            return graph, "pdf"
    elif path.suffix.lower() not in RASTER_IMAGE_FORMATS:
        return read_design(path, data)

    try:
        # Preserve the bytes used for the recorded digest even if a watched
        # file is replaced while the external image reader is opening it.
        with TemporaryDirectory() as work:
            snapshot = Path(work) / ("input" + path.suffix)
            snapshot.write_bytes(data)
            proposal = propose_scan(snapshot, {"automatic": True, "pdf_sha256": digest})
    except ModuleNotFoundError as exc:
        if exc.name != "cv2":
            raise
        raise ValueError("Scan recognition requires OpenCV. Run python -m pip install -r "
                         "requirements-review.txt in the Circuit2DSP checkout, then retry.") from exc
    draft = proposal.get("draft_review")
    if not draft:
        raise ValueError("Review unresolved scan labels and connections in Studio.")
    lines = []
    for part in draft["components"]:
        first, second = part["pins"]
        lines.append(" ".join((part["id"], first["net"], second["net"], part["value"])))
    graph = parse_text_netlist("\n".join(lines))
    for part, body in zip(graph["components"], draft["components"], strict=True):
        part["origin"] = {"kind": "scan", "page": 1, "pins": body["pins"]}
    return graph, "scan"


def value(part):
    """Compare engineering units exactly, including equivalent labels such as 1k and 1000."""
    literal = part["literal"]
    if part["value"] is None:
        return literal
    number, suffix = re.fullmatch(r"([0-9.]+)([a-z]*)", literal).groups()
    return Fraction(number) * Fraction(str(SCALE[suffix]))


def compare_graphs(graph, reference):
    """Require a bijection of internal nodes and fixed input, output and ground."""
    expected = {part["id"]: part for part in reference["components"]}
    if set(expected) != {p["id"] for p in graph["components"]}:
        raise ValueError("Component identifiers differ from the reference.")
    mapping = {node: node for node in ("in", "out", "0")}
    reverse = mapping.copy()
    for part in graph["components"]:
        name = part["id"]
        other = expected[name]
        if value(part) != value(other):
            raise ValueError(f"{name.upper()} value or model differs from the reference.")
        for pin, target in zip(part["pins"], other["pins"], strict=True):
            a, b = pin["node"], target["node"]
            if (pin["role"] != target["role"] or mapping.setdefault(a, b) != b
                    or reverse.setdefault(b, a) != a):
                raise ValueError(f"{name.upper()} pin {pin['role']} differs from the reference.")
    return {a: b for a, b in mapping.items() if a in graph["nodes"]}


def original_source_receipt(kind, digest, native, graph, model=None, data=None):
    """Certify only known exact original bytes and complete, independently reviewed graphs.

    A successful parser, an XML resemblance or a matching manually supplied
    reference is never treated as the completeness of the original design.
    """
    from circuit2dsp.source_completeness import LEN_POPP_SOURCE, verify_len_popp_topology
    from circuit2dsp.owned_source_contracts import OWNED, verify_owned_xml
    from circuit2dsp.owned_text_contracts import OWNED_TEXT, verify_owned_text
    result = {"status": "unverified", "input_sha256": digest, "input_kind": kind,
              "modeled_components": len(graph["components"]), "physical_fidelity": "not_run",
              "projected_netlist_sha256": sha256(to_netlist(graph).encode()).hexdigest(),
              "reason": "No independently pinned complete original-source graph for these input bytes."}
    if kind == "kicad_attenuator" and digest == LEN_POPP_SOURCE["sha256"]:
        evidence = verify_len_popp_topology(native)
        if model is None:
            raise ValueError("Complete source requires declared attenuator ports and load.")
        expected, _ = project_attenuator(evidence, model["input_jack"], model["load_ohms"])
        compare_graphs(expected, graph)
        result.update(status="source_graph_verified", source_kind="external-native",
                      native_xml_sha256=sha256(native).hexdigest(), source_components=5,
                      source_contacts=12, source_connected_nets=4, explicit_no_connects=2,
                      source_components_accounted=5, modeled_source_resistors=3,
                      source_connector_boundaries=2, assumed_external_loads=1)
        result.pop("reason")
    elif kind == "kicad":
        matches = [(id, entry) for id, entry in OWNED.items() if digest == entry[1]]
        if matches:
            [(id, (_, _, values, partitions))] = matches
            expected = verify_owned_xml(id, native)
            compare_graphs(expected, graph)
            result.update(status="source_graph_verified", source_kind="authored-ideal",
                          source_id=id, native_xml_sha256=sha256(native).hexdigest(),
                          source_components=len(values), source_components_accounted=len(values),
                          source_contacts=sum(len(group) for group in partitions.values()),
                          source_connected_nets=len(partitions), explicit_no_connects=0)
            result.pop("reason")
    elif kind == "netlist":
        matches = [(id, entry) for id, entry in OWNED_TEXT.items() if digest == entry[1]]
        if matches:
            [(id, _)] = matches
            expected=verify_owned_text(id,data)
            compare_graphs(expected,graph)
            result.update(status="source_graph_verified",source_kind="authored-text",source_id=id,
                          source_components=len(expected["components"]),
                          source_components_accounted=len(expected["components"]),
                          source_defined_terminals=sum(len(part["pins"]) for part in expected["components"]),
                          source_connected_nets=len(expected["nodes"]))
            result.pop("reason")
    return result


def empty_destination(path):
    """Check the path itself so a symlink cannot stand in for an empty directory."""
    try:
        entry = path.lstat()
    except FileNotFoundError:
        return None
    if stat.S_ISLNK(entry.st_mode):
        raise ValueError("Choose a new or empty output directory, not a symbolic link.")
    if not stat.S_ISDIR(entry.st_mode) or any(path.iterdir()):
        raise ValueError("Choose a new or empty output directory.")
    return (entry.st_dev, entry.st_ino, entry.st_uid, entry.st_gid, entry.st_mode)


def convert(path: Path, destination: Path, reference=None, *, wdf=False, wdf_header=None, opamp=None,
            attenuator_input=None, output_load_ohms=None, mna_audit=False, mna_audit_rlc=False, mna_kernel_rlc=False,
            signed_sallen_key=False, sallen_two_word=None, require_complete_source=False):
    """Keep the measured source, normalized deck and extraction evidence together."""
    original_destination = empty_destination(destination)
    if sallen_two_word is not None and sallen_two_word not in ("direct","signed"):
        raise ValueError("Choose explicit direct or signed two-word form.")
    precision_requested=signed_sallen_key or sallen_two_word is not None
    precision_receipt="sallen_precision" if signed_sallen_key else "sallen_two_word"
    precision_label="Signed Sallen-Key" if signed_sallen_key else "Two-word Sallen-Key"
    if sum(map(bool,(mna_audit,mna_audit_rlc,mna_kernel_rlc,signed_sallen_key,sallen_two_word))) > 1:
        raise ValueError("Choose one experimental MNA audit or candidate profile.")
    inductive_mna = mna_audit_rlc or mna_kernel_rlc
    require_mna = mna_audit or inductive_mna
    bounded_text=precision_requested or require_mna
    text_label=precision_label+" precision" if precision_requested else "MNA audit"
    if require_mna and (wdf or wdf_header is not None or opamp is not None
                        or attenuator_input is not None or output_load_ohms is not None):
        raise ValueError("MNA audit requires fixed passive text export without other model options.")
    boundary = model = native = None
    if precision_requested and (wdf or wdf_header is not None or opamp is not None
                              or attenuator_input is not None or output_load_ohms is not None):
        raise ValueError(f"{precision_label} precision requires ideal text export without other model options.")
    if attenuator_input is not None or output_load_ohms is not None:
        if attenuator_input is None or output_load_ohms is None:
            raise ValueError("Supply both --attenuator-input and --output-load-ohms.")
        if wdf or wdf_header is not None or opamp is not None:
            raise ValueError("The attenuator pilot exports a fixed passive Vult model only.")
        suffix = path.suffix.lower()
        if suffix not in {".xml", ".kicad_sch"}:
            raise ValueError("Supply a native KiCad schematic or XML for the attenuator model.")
        with path.open("rb") as stream:
            data = stream.read(4 * 1024 * 1024 + 1)
        if len(data) > 4 * 1024 * 1024:
            raise ValueError("Use a single-sheet KiCad source of at most 4 MiB.")
        digest = sha256(data).hexdigest()
        native = export_xml(data) if suffix == ".kicad_sch" else data
        boundary = inspect_attenuator(native)
        if boundary is None:
            raise ValueError("This KiCad source is not a verified two-jack attenuator.")
        graph, model = project_attenuator(boundary, attenuator_input, output_load_ohms)
        kind = "kicad_attenuator" if suffix == ".kicad_sch" else "kicad_xml_attenuator"
    else:
        if bounded_text:
            if path.suffix.lower() in {".pdf",".kicad_sch",".xml",*RASTER_IMAGE_FORMATS}:
                raise ValueError(f"{text_label} supports plain text netlists only.")
            with path.open("rb") as stream:
                data=stream.read(65537)
            if len(data)>65536:
                raise ValueError(f"{text_label} requires a plain text deck up to 64 KiB.")
            if is_kicad_style_spice(data):
                raise ValueError(f"{text_label} supports plain text netlists only.")
        else:
            data = path.read_bytes()
        digest = sha256(data).hexdigest()
        if path.suffix.lower() == ".kicad_sch":
            # One snapshot and one native export; bind the completeness
            # receipt to those same source bytes and exported contacts.
            native = export_xml(data)
            graph, kind = read_kicad(native), "kicad"
        else:
            graph, kind = read_graph(path, data, digest)
    coverage = original_source_receipt(kind, digest, native, graph, model, data)
    if require_complete_source and coverage["status"] != "source_graph_verified":
        raise ValueError("Complete original source graph is not certified; no export was published.")
    if require_mna:
        if kind != "netlist":
            raise ValueError("MNA audit supports plain passive text netlists only.")
        from scripts.check_mna_reduction import checked_model, checked_rlc_model
        (checked_rlc_model if inductive_mna else checked_model)(data)
        if mna_kernel_rlc:
            from circuit2dsp.second_order import series_rlc_terms
            series_rlc_terms(graph)
    if precision_requested:
        if kind != "netlist":
            raise ValueError(f"{precision_label} precision supports plain text netlists only.")
        from scripts.check_sallen_signed_export import signed_scope,two_word_scope
        if signed_sallen_key:
            signed_scope(data,graph)
        else:
            two_word_scope(data,graph,form=sallen_two_word)
    comparison = {"status": "not_run"}
    if reference:
        if reference.samefile(path):
            raise ValueError("Use an independent reference file.")
        original = reference.read_bytes()
        expected, source_kind = read_design(reference, original)
        mapping = compare_graphs(graph, expected)
        comparison = {"status": "matched", "kind": source_kind, "sha256": sha256(original).hexdigest(), "nodes": mapping}
    elif kind == "scan":
        raise ValueError("Supply an independent --reference netlist or review the scan in Studio.")
    deck = to_netlist(graph)
    source = analyze_graph(graph, digest)["source"]
    if opamp is not None:
        from circuit2dsp.passive import passive_source
        from scripts.spice_decks import ac_deck
        if wdf or wdf_header is not None:
            raise ValueError("WDF export only supports passive circuits.")
        source = passive_source(graph, opamp=opamp)
    result = compare_filter(path.stem, deck, source, opamp=opamp)
    report = {
        "status": "passed" if result.passou else "failed",
        "input_sha256": digest,
        "graph": graph,
        "input_kind": kind,
        "reference": comparison,
        "analysis": result.teste,
        "measurement": result.detalhes,
        "hardware": "not_run",
        "source_completeness": coverage,
    }
    if model is not None:
        model["original_input_sha256"] = digest
        model["netlist_sha256"] = sha256(deck.encode()).hexdigest()
        model["vult_sha256"] = sha256(source.encode()).hexdigest()
        report["attenuator_model"] = model
        report["native_attenuator"] = boundary
    if not result.passou:
        return report

    if precision_requested:
        from scripts.check_sallen_signed_export import signed_candidate,two_word_candidate
        try:
            if signed_sallen_key:
                candidate,evidence=signed_candidate(data,graph,source,result.detalhes)
            else:
                candidate,evidence=two_word_candidate(data,graph,source,result.detalhes,form=sallen_two_word)
        except (ValueError,OSError,RuntimeError,subprocess.SubprocessError,UnverifiedBlock) as exc:
            report[precision_receipt]={"status":"blocked","reason":str(exc)}
            if sallen_two_word is not None:
                report[precision_receipt]["form"]=sallen_two_word
            report["status"]="unverified"
            return report
        if not isinstance(evidence,dict) or type(evidence.get("candidate_passed")) is not bool:
            report[precision_receipt]={"status":"blocked","reason":"Malformed candidate receipt."}
            if sallen_two_word is not None:
                report[precision_receipt]["form"]=sallen_two_word
            report["status"]="unverified"
            return report
        report[precision_receipt]={"status":"passed" if evidence["candidate_passed"] else "failed",
                                    "comparison":evidence,
                                    "original_analysis":report["analysis"],
                                    "original_measurement":report["measurement"]}
        if sallen_two_word is not None:
            report[precision_receipt]["form"]=sallen_two_word
            if evidence.get("form")!=sallen_two_word:
                report[precision_receipt].update(status="blocked",reason="Candidate form receipt differs.")
                report["status"]="unverified"
                return report
        if not evidence["candidate_passed"]:
            report["status"]="failed"
            return report
        if sallen_two_word is not None:
            from circuit2dsp.sallen_precision import experimental_two_word_sallen_source
            if candidate!=experimental_two_word_sallen_source(graph,form=sallen_two_word):
                report[precision_receipt].update(status="blocked",reason="Candidate source form differs.")
                report["status"]="unverified"
                return report
        measurement=evidence.get("candidate_measurement",{})
        candidate_hash=sha256(candidate.encode()).hexdigest()
        if (evidence.get("input_sha256")!=digest or
                evidence.get("original_source_sha256")!=sha256(source.encode()).hexdigest() or
                evidence.get("candidate_source_sha256")!=candidate_hash or
                measurement.get("source_sha256")!=candidate_hash or
                measurement.get("netlist_sha256")!=sha256(deck.encode()).hexdigest()):
            report[precision_receipt].update(status="blocked",reason="Candidate receipt identity differs.")
            report["status"]="unverified"
            return report
        report["analysis"]="ac"
        report["measurement"]=measurement
        source=candidate

    if mna_kernel_rlc:
        from scripts.check_mna_reduction import series_rlc_candidate
        try:
            candidate, evidence = series_rlc_candidate(data, graph, source)
        except (ValueError, OSError, subprocess.SubprocessError) as exc:
            report["mna_kernel"] = {"status":"blocked","reason":str(exc)}
            report["status"] = "unverified"
            return report
        report["mna_kernel"] = {"status":"passed" if evidence["passed"] else "failed",
                                "comparison":evidence,
                                "original_analysis":report["analysis"],
                                "original_measurement":report["measurement"]}
        if not evidence["passed"]:
            report["status"]="failed"
            return report
        candidate_result=compare_filter(path.stem,deck,candidate)
        if not candidate_result.passou:
            report["mna_kernel"]["status"]="failed"
            report["mna_kernel"]["candidate_measurement"]=candidate_result.detalhes
            report["status"]="failed"
            return report
        report["analysis"]=candidate_result.teste
        report["measurement"]=candidate_result.detalhes
        source=candidate

    if require_mna:
        from scripts.check_mna_reduction import RLC_SCOPE, SCOPE, compare_checked_product
        try:
            options={"rlc":inductive_mna}
            if mna_kernel_rlc:
                options["native_float"]=True
            report["mna_audit"] = compare_checked_product(data, graph, source, **options)
        except (ValueError, OSError, subprocess.SubprocessError) as exc:
            report["mna_audit"] = {"scope": RLC_SCOPE if inductive_mna else SCOPE,
                                   "status": "blocked", "reason": str(exc)}
        report["mna_audit"]["profile"] = "rlc" if inductive_mna else "rc"
        if report["mna_audit"]["status"] != "passed":
            report["status"] = "failed" if report["mna_audit"]["status"] == "failed" else "unverified"
            if mna_kernel_rlc:
                report["mna_kernel"]["status"]=report["mna_audit"]["status"]
            return report

        from scripts.verify_mna_receipt import validate_report
        from scripts.mna_conservation import conservation
        from scripts.mna_frequency_receipt import validate_frequency_receipt
        try:
            profile="rlc-kernel" if mna_kernel_rlc else ("rlc" if inductive_mna else "rc")
            validate_frequency_receipt(report["mna_audit"],data,graph,source,
                                       rlc=inductive_mna,native_float=mna_kernel_rlc)
            report["mna_audit"]["conservation"]=conservation(graph,report["mna_audit"])
            if report["mna_audit"]["conservation"]["status"]!="passed":
                raise ValueError("MNA complex-probe conservation failed.")
            # Reconcile precisely the JSON representation that will be written,
            # including ordinary NumPy scalar AC points.
            encoded=json.loads(json.dumps(report,allow_nan=False))
            validate_report(data,deck.encode(),source.encode(),encoded,profile=profile)
        except (ValueError,TypeError,KeyError,OverflowError) as exc:
            report["mna_audit"].update(status="blocked",reason=str(exc))
            report["status"]="unverified"
            if mna_kernel_rlc:
                report["mna_kernel"]["status"]="blocked"
            return report

    processor = None
    if wdf or wdf_header is not None:
        from circuit2vult.wdf import verify_wdf
        processor, report["wdf"] = verify_wdf(graph, deck, source, wdf_header)
        if report["wdf"]["status"] != "passed":
            report["status"] = report["wdf"]["status"]
            return report

    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent) as staging:
        folder = Path(staging) / "bundle"
        folder.mkdir(mode=0o700)
        (folder / "circuit.cir").write_bytes(deck.encode())
        (folder / "Circuit.vult").write_bytes(source.encode())
        if opamp is not None:
            reference_deck = ac_deck(deck, sweep=True, opamp=opamp).encode()
            (folder / "reference.sp").write_bytes(reference_deck)
            report["measurement"]["reference_sha256"] = sha256(reference_deck).hexdigest()
        if processor is not None:
            (folder / "CircuitWdf.h").write_bytes(processor.encode())
        (folder / "report.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
        if empty_destination(destination) != original_destination:
            raise ValueError("The output directory changed during verification. Choose a new destination and retry.")
        if original_destination is not None:
            entry = folder.stat()
            if (entry.st_uid, entry.st_gid) != original_destination[2:4]:
                raise ValueError("Cannot preserve output directory ownership. Choose a new destination and retry.")
            # Keep caller-specified permissions and copy supported metadata. The
            # parent staging directory stays private until the final rename.
            shutil.copystat(destination, folder)
        folder.rename(destination)
    return report


def run(path, destination, reference, *, wdf=False, wdf_header=None, opamp=None,
        attenuator_input=None, output_load_ohms=None, mna_audit=False, mna_audit_rlc=False, mna_kernel_rlc=False,
        signed_sallen_key=False, sallen_two_word=None, require_complete_source=False):
    try:
        header = wdf_header.read_bytes() if wdf_header is not None else None
        from circuit2dsp.opamp import DominantPole
        model = DominantPole(*opamp) if opamp else None
        report = convert(path, destination, reference, wdf=wdf, wdf_header=header, opamp=model,
                         attenuator_input=attenuator_input, output_load_ohms=output_load_ohms,
                         mna_audit=mna_audit, mna_audit_rlc=mna_audit_rlc, mna_kernel_rlc=mna_kernel_rlc,
                         signed_sallen_key=signed_sallen_key, sallen_two_word=sallen_two_word,
                         require_complete_source=require_complete_source)
    except (ValueError, OSError, UnverifiedBlock) as exc:
        print(json.dumps({"status": "unverified", "reason": str(exc)}))
        return 1
    if report["status"] != "passed":
        print(json.dumps(report, allow_nan=False))
        return 1
    summary = {"status": "passed", "analysis": report["analysis"], "output": str(destination),
               "source_completeness": report["source_completeness"]["status"]}
    if "wdf" in report:
        summary["wdf"] = report["wdf"]["processor"]
    if "mna_audit" in report:
        summary["mna_audit"] = report["mna_audit"]["status"]
        summary["mna_audit_profile"] = report["mna_audit"]["profile"]
    if "mna_kernel" in report:
        summary["mna_kernel"] = report["mna_kernel"]["status"]
    if "sallen_precision" in report:
        summary["sallen_precision"] = report["sallen_precision"]["status"]
    if "sallen_two_word" in report:
        summary["sallen_two_word"] = report["sallen_two_word"]["status"]
        summary["form"] = report["sallen_two_word"]["form"]
    print(json.dumps(summary))
    return 0
