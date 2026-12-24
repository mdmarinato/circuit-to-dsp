"""Compare KiCad PDF review hotspots with native KiCad XML; never infer wiring."""

import argparse
from collections import defaultdict
import hashlib
import io
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path

import pdfplumber
from pdfminer.psparser import PSLiteral

from circuit2dsp.vector_kicad import PROPERTY_PAIR

_STRING = r'"(?:[^"\\\x00-\x1f]|\\(?:["\\/bfnrt]|u[0-9a-fA-F]{4}))*"'
_ROW = re.compile(
    r'\s*\[(' + _STRING + r')(?:\s*,\s*' + _STRING + r')?\],'
)
_REF = re.compile(r'[A-Za-z][A-Za-z0-9_.+/-]{0,79}')
_FOOTER = re.compile(r'^Sheet: (/.*)\s*$', re.MULTILINE)
_REV = re.compile(r'^Size:.*\bRev:[ \t]*(.*)$', re.MULTILINE)


def literal_fields(payload):
    """Decode the known exporter grammar as data, never execute PDF JS."""
    if not isinstance(payload, bytes) or len(payload) > 16384:
        return {}
    try:
        text = payload.decode('utf-8')
        prefix, suffix = 'ShM([', ']);'
        if not text.startswith(prefix) or not text.endswith(suffix):
            return {}
        body = text[len(prefix):-len(suffix)].rstrip()
        result = {}
        offset = 0
        while offset < len(body):
            row = _ROW.match(body, offset)
            if not row:
                return {}
            offset = row.end()
            name, sep, value = json.loads(row[1]).partition(' = ')
            if not sep or not name or name in result:
                return {}
            result[name] = value
        return result
    except (ValueError, UnicodeError, RecursionError):
        return {}


def _singleton(parent, tag, *, required=False, scalar=False):
    nodes = parent.findall(tag)
    if len(nodes) > 1 or (required and not nodes):
        raise ValueError(f'expected one XML {tag} element')
    if not nodes:
        return None
    node, = nodes
    if scalar and len(node):
        raise ValueError(f'expected literal XML {tag} element')
    return node


def _literal_text(parent, tag):
    node = _singleton(parent, tag, scalar=True)
    return (node.text or '') if node is not None else ''


def _is_literal(value, expected):
    return isinstance(value, PSLiteral) and value.name == expected


def _popup_payload(annotation):
    if not isinstance(annotation, dict):
        return None
    data = annotation.get('data')
    if not isinstance(data, dict) or not _is_literal(data.get('Subtype'), 'Link'):
        return None
    action = data.get('A')
    if (not isinstance(action, dict) or not _is_literal(action.get('S'), 'JavaScript')
            or ('Type' in action and not _is_literal(action['Type'], 'Action'))):
        return None
    return action.get('JS')


def _footer_labels(page):
    """Read the locally aligned KiCad title block, not a full-page text line."""
    left, top, _, _ = page.bbox
    words = [w for w in page.extract_words()
             if w["x0"] >= left + page.width * .50
             and w["top"] >= top + page.height * .70]

    def anchors(label):
        return [w for w in words if w["text"] == label]

    def same_row(a, b):
        return abs(a["top"] - b["top"]) <= 1.5

    def aligned(a, b):
        return abs(a["x0"] - b["x0"]) <= 2

    def value_after(label):
        right = label["x1"]
        parts = []
        for word in sorted(words, key=lambda w: w["x0"]):
            if word["x0"] < right or not same_row(label, word):
                continue
            if word["x0"] - right > 8:
                break  # Adjacent drawing or title-block cell, not the value.
            parts.append(word["text"])
            right = word["x1"]
        return " ".join(parts)

    files, sizes = anchors("File:"), anchors("Size:")
    if not files and not sizes:
        printed = page.extract_text() or ""
        return _FOOTER.findall(printed), _REV.findall(printed)
    if len(files) > 16 or len(sizes) > 16:
        return [], []
    blocks = [(f, s) for f in files for s in sizes
              if aligned(f, s) and 12 <= s["top"] - f["top"] <= 34]
    if len(blocks) != 1:
        return [], []
    file_label, size_label = blocks[0]
    sheet_labels = [w for w in anchors("Sheet:")
                    if aligned(w, file_label) and 4 <= file_label["top"] - w["top"] <= 18]
    revision_labels = [w for w in anchors("Rev:")
                       if w["x0"] > size_label["x1"] and same_row(w, size_label)]
    if len(sheet_labels) != 1 or len(revision_labels) != 1:
        return [], []
    return [value_after(sheet_labels[0])], [value_after(revision_labels[0])]


def _read_bounded(path, limit):
    with path.open('rb') as stream:
        raw = stream.read(limit + 1)
    if not 0 < len(raw) <= limit:
        raise ValueError('input is empty or exceeds audit bounds')
    return raw


def compare(pdf_path, xml_path):
    """Return literal value/footprint locations and explicit comparison gaps."""
    pdf_path, xml_path = Path(pdf_path), Path(xml_path)
    pdf_bytes = _read_bounded(pdf_path, 32 * 1024**2)
    xml_bytes = _read_bounded(xml_path, 16 * 1024**2)
    # KiCad exports UTF-8; canonical UTF-8 decoding also prevents a NUL-encoded DTD bypass.
    xml_text = xml_bytes.decode('utf-8-sig')
    if '\x00' in xml_text or re.search(r'<!\s*(?:DOCTYPE|ENTITY)\b', xml_text, re.I):
        raise ValueError('external or nonliteral XML is unsupported')
    root = ET.fromstring(xml_text)
    if root.tag != 'export':
        raise ValueError('expected KiCad XML export')
    design = _singleton(root, 'design', required=True)
    components = _singleton(root, 'components', required=True)
    sheets = {}
    for sheet in design.findall('sheet'):
        key = sheet.get('name', '')
        if not key.startswith('/') or key in sheets:
            raise ValueError('missing or duplicate XML sheet path')
        title = _singleton(sheet, 'title_block')
        sheets[key] = _literal_text(title, 'rev') if title is not None else ''
    if not sheets or len(sheets) > 100:
        raise ValueError('expected 1–100 XML sheet paths')
    expected = {}
    for comp in components.findall('comp'):
        ref = comp.get('ref', '')
        path_node = _singleton(comp, 'sheetpath', required=True, scalar=True)
        path = path_node.get('names')
        if path not in sheets or not _REF.fullmatch(ref) or (path, ref) in expected:
            raise ValueError('missing or duplicate XML sheet/ref identity')
        expected[path, ref] = {
            pdf_key: value for pdf_key, xml_key in [('Value', 'value'), ('Footprint', 'footprint')]
            if (value := _literal_text(comp, xml_key))
        }

    pages = {}
    rows = defaultdict(list)
    legacy = set()
    ambiguities = []
    duplicated = set()
    with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
        if pdf.metadata.get('Producer') != 'KiCad PDF' or len(pdf.pages) > 100:
            raise ValueError('expected KiCad PDF with at most 100 pages')
        for page in pdf.pages:
            paths, printed_revisions = _footer_labels(page)
            if len(paths) != 1 or paths[0].strip() not in sheets:
                ambiguities.append({'page': page.page_number, 'reason': 'missing_or_ambiguous_sheet'})
                continue
            path = paths[0].strip()
            if path in pages:
                duplicated.add(path)
                ambiguities.append({'page': page.page_number, 'reason': 'repeated_sheet'})
                continue
            pages[path] = page.page_number
            revisions = [value.strip() for value in printed_revisions]
            expected_revision = sheets[path]
            accepted_revisions = ([expected_revision],) if expected_revision else ([], [''])
            if revisions not in accepted_revisions:
                ambiguities.append({'page': page.page_number, 'reason': 'revision_mismatch'})
                continue
            try:
                annotations = page.annots
            except (AttributeError, KeyError, TypeError, ValueError):
                # pdfplumber normalizes all links (including URI actions) before
                # yielding entries. A malformed action can fail inside that step.
                ambiguities.append({'page': page.page_number, 'reason': 'malformed_annotations'})
                continue
            for annotation in annotations:
                payload = _popup_payload(annotation)
                old = PROPERTY_PAIR.fullmatch(payload) if isinstance(payload, bytes) else None
                if old:
                    legacy.add((path, old[1].decode('ascii').lower(), old[2].decode('utf8', errors='replace')))
                fields = literal_fields(payload)
                ref = fields.get('Reference', '')
                if not _REF.fullmatch(ref):
                    continue
                x0, top, x1, bottom = (annotation[k] for k in ('x0', 'top', 'x1', 'bottom'))
                box = None
                if 0 <= x0 < x1 <= page.width and 0 <= top < bottom <= page.height:
                    box = tuple(round(v, 3) for v in (x0, top, x1, bottom))
                # A literal conflict is still a conflict when its box cannot
                # be used for navigation. A box is required to confirm a match.
                rows[path, ref].append((fields, box))

    for path in duplicated:
        del pages[path]
    findings = []
    for (sheet, ref), wanted in sorted(expected.items()):
        forms = rows[sheet, ref] if sheet in pages else []
        for field, want in wanted.items():
            seen = {values[field] for values, _ in forms if field in values}
            located = {values[field] for values, box in forms
                       if box is not None and field in values}
            status = ('ambiguous' if len(seen) > 1 else 'missing' if not located
                      else 'matched' if want in located else 'mismatch')
            # A multi-unit part can have several legitimate locations on a sheet.
            findings.append({'sheet': sheet, 'ref': ref, 'field': field, 'status': status,
                             'legacy_match': sheet in pages and field == 'Value' and (sheet, ref.lower(), want) in legacy,
                             'page': pages.get(sheet),
                             'boxes': sorted({box for values, box in forms if box is not None and values.get(field) == want})
                             if status == 'matched' else []})
    counts = {status: sum(r['status'] == status for r in findings)
              for status in ('matched', 'missing', 'ambiguous', 'mismatch')}
    return {'scope': 'literal_fields_only', 'connectivity_verified': False, 'export_ready': False,
            'pdf_sha256': hashlib.sha256(pdf_bytes).hexdigest(),
            'xml_sha256': hashlib.sha256(xml_bytes).hexdigest(),
            'sheet_paths_seen': sorted(pages), 'missing_sheet_paths': sorted(sheets.keys() - pages.keys()),
            'sheet_problems': ambiguities,
            'counts': counts, 'fields': findings,
            'legacy_value_matches': sum(r['legacy_match'] for r in findings)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pdf')
    parser.add_argument('xml')
    args = parser.parse_args()
    try:
        result = compare(args.pdf, args.xml)
    except (OSError, ValueError, ET.ParseError) as exc:
        parser.exit(2, f'{exc}\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
