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

from circuit2dsp.vector_kicad import _component_properties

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
    sheets = {}
    for sheet in root.findall('./design/sheet'):
        key = sheet.get('name', '')
        if not key.startswith('/') or key in sheets:
            raise ValueError('missing or duplicate XML sheet path')
        sheets[key] = sheet.findtext('./title_block/rev', '')
    if not sheets or len(sheets) > 100:
        raise ValueError('expected 1–100 XML sheet paths')
    expected = {}
    for comp in root.findall('./components/comp'):
        ref = comp.get('ref', '')
        path_node = comp.find('sheetpath')
        path = path_node.get('names') if path_node is not None else None
        if path not in sheets or not _REF.fullmatch(ref) or (path, ref) in expected:
            raise ValueError('missing or duplicate XML sheet/ref identity')
        expected[path, ref] = {
            pdf_key: value for pdf_key, xml_key in [('Value', 'value'), ('Footprint', 'footprint')]
            if (value := comp.findtext(xml_key, ''))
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
            printed = page.extract_text() or ''
            paths = _FOOTER.findall(printed)
            if len(paths) != 1 or paths[0].strip() not in sheets:
                ambiguities.append({'page': page.page_number, 'reason': 'missing_or_ambiguous_sheet'})
                continue
            path = paths[0].strip()
            if path in pages:
                duplicated.add(path)
                ambiguities.append({'page': page.page_number, 'reason': 'repeated_sheet'})
                continue
            pages[path] = page.page_number
            revisions = [value.strip() for value in _REV.findall(printed)]
            if sheets[path] and revisions != [sheets[path]]:
                ambiguities.append({'page': page.page_number, 'reason': 'revision_mismatch'})
                continue
            for ref, val, _ in _component_properties(page):
                legacy.add((path, ref.lower(), val))
            for annotation in page.annots:
                fields = literal_fields(annotation['data'].get('A', {}).get('JS'))
                ref = fields.get('Reference', '')
                if not _REF.fullmatch(ref):
                    continue
                x0, top, x1, bottom = (annotation[k] for k in ('x0', 'top', 'x1', 'bottom'))
                if 0 <= x0 < x1 <= page.width and 0 <= top < bottom <= page.height:
                    rows[path, ref].append((fields, [round(v, 3) for v in (x0, top, x1, bottom)]))

    for path in duplicated:
        del pages[path]
    findings = []
    for (sheet, ref), wanted in sorted(expected.items()):
        forms = rows[sheet, ref] if sheet in pages else []
        for field, want in wanted.items():
            seen = {values[field] for values, _ in forms if field in values}
            status = ('matched' if seen == {want} else 'missing' if not seen
                      else 'ambiguous' if len(seen) > 1 else 'mismatch')
            # A multi-unit part can have several legitimate locations on a sheet.
            findings.append({'sheet': sheet, 'ref': ref, 'field': field, 'status': status,
                             'legacy_match': sheet in pages and field == 'Value' and (sheet, ref.lower(), want) in legacy,
                             'page': pages.get(sheet),
                             'boxes': sorted({tuple(box) for values, box in forms if values.get(field) == want})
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
