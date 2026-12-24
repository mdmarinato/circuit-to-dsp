"""Owned PDF annotation boundary fixtures (no arbitrary viewer JS is executed)."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from circuit2dsp.pdf_field_compare import compare, literal_fields


XML = '''<export><design>
<sheet name="/Left/"><title_block><rev>A</rev></title_block></sheet>
<sheet name="/Right/"><title_block><rev>A</rev></title_block></sheet>
</design><components>
<comp ref="R1"><value>10k</value><footprint>Owned:R</footprint>
<sheetpath names="/Left/"/></comp>
<comp ref="R1"><value>22k</value><footprint>Owned:R</footprint>
<sheetpath names="/Right/"/></comp>
</components></export>'''


def popup(value):
    fields = ('Reference = R1', 'Value = ' + value, 'Footprint = Owned:R')
    return 'ShM([\n' + ''.join('[' + json.dumps(s) + '],\n' for s in fields) + ']);'


def make_pdf(specs, producer='KiCad PDF'):
    """Write a small owned PDF, including independent sheet labels and boxes."""
    objects = ['', '', f'<< /Producer ({producer}) >>',
               '<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>']
    ids = []
    for sheet, rev, actions in specs:
        stream = f'BT /F1 12 Tf 15 90 Td (Sheet: {sheet}) Tj 0 -20 Td (Size: A Rev: {rev}) Tj ET'
        objects.append(f'<< /Length {len(stream)} >>\nstream\n{stream}\nendstream')
        content = len(objects)
        annots = []
        for i, action in enumerate(actions):
            hex_action = action.encode().hex()
            x0 = 40 + 25 * i
            objects.append(
                f'<< /Type /Annot /Subtype /Link /Rect [{x0} 40 {x0 + 20} 60] '
                f'/A << /S /JavaScript /JS <{hex_action}> >> >>'
            )
            annots.append(f'{len(objects)} 0 R')
        objects.append(
            f'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 200 200] '
            f'/Resources << /Font << /F1 4 0 R >> >> /Contents {content} 0 R '
            f'/Annots [{" ".join(annots)}] >>'
        )
        ids.append(f'{len(objects)} 0 R')
    objects[0] = '<< /Type /Catalog /Pages 2 0 R >>'
    objects[1] = f'<< /Type /Pages /Kids [{" ".join(ids)}] /Count {len(ids)} >>'
    pdf = b'%PDF-1.7\n'
    offsets = []
    for i, obj in enumerate(objects, 1):
        offsets.append(len(pdf))
        pdf += f'{i} 0 obj\n{obj}\nendobj\n'.encode()
    index = len(pdf)
    pdf += f'xref\n0 {len(objects) + 1}\n0000000000 65535 f \n'.encode()
    pdf += ''.join(f'{offset:010} 00000 n \n' for offset in offsets).encode()
    return pdf + (
        f'trailer\n<< /Root 1 0 R /Info 3 0 R /Size {len(objects) + 1} >>\n'
        f'startxref\n{index}\n%%EOF\n'
    ).encode()


class PDFFieldCompareTests(unittest.TestCase):
    def result(self, specs, xml=XML):
        with TemporaryDirectory() as tmp:
            pdf_path, xml_path = (Path(tmp) / name for name in ('owned.pdf', 'owned.xml'))
            pdf_path.write_bytes(make_pdf(specs))
            xml_path.write_text(xml, encoding='utf8')
            result = compare(pdf_path, xml_path)
        self.assertFalse(result['connectivity_verified'])
        self.assertFalse(result['export_ready'])
        return result

    def test_repeated_designator_is_bound_by_sheet_not_by_page_number(self):
        result = self.result([('/Right/', 'A', [popup('22k')]), ('/Left/', 'A', [popup('10k')])])
        self.assertEqual(result['counts']['matched'], 4)
        by_sheet = {f['sheet']: (f['page'], f['boxes']) for f in result['fields']}
        self.assertEqual(by_sheet, {'/Left/': (2, [(40, 140, 60, 160)]),
                                    '/Right/': (1, [(40, 140, 60, 160)])})

    def test_excluded_metadata_wrong_revision_and_mismatch_never_match_values(self):
        for left, right, status in (
            (('A', []), ('A', []), 'missing'),
            (('OLD', [popup('10k')]), ('OLD', [popup('22k')]), 'missing'),
            (('A', [popup('22k')]), ('A', [popup('10k')]), 'mismatch'),
        ):
            result = self.result([('/Left/', *left), ('/Right/', *right)])
            values = [f for f in result['fields'] if f['field'] == 'Value']
            self.assertEqual([f['status'] for f in values], [status, status])
            self.assertTrue(all(not f['boxes'] for f in values))

    def test_repeated_page_and_conflicting_hotspots_are_not_guessed(self):
        result = self.result([('/Left/', 'A', [popup('10k')]), ('/Left/', 'A', [popup('10k')]),
                              ('/Right/', 'A', [popup('22k'), popup('23k')])])
        self.assertEqual(result['counts'], {'matched': 1, 'missing': 2, 'ambiguous': 1, 'mismatch': 0})
        self.assertEqual(result['sheet_problems'], [{'page': 2, 'reason': 'repeated_sheet'}])
        self.assertEqual(result['missing_sheet_paths'], ['/Left/'])

    def test_literal_grammar_ignores_link_data_and_rejects_executable_suffixes(self):
        source = b'ShM([\n["Reference = V/Oct1"],\n["Value = 1\\u0025"],["Datasheet = url", "url"],\n]);'
        self.assertEqual(literal_fields(source)['Value'], '1%')
        for invalid in (source + b'launch();', source.replace(b'"url"', b'launch()'),
                        source.replace(b'"Datasheet = url"', b'"Value = overridden"')):
            self.assertEqual(literal_fields(invalid), {})

    def test_xml_declarations_and_same_sheet_repeated_refs_are_rejected(self):
        for invalid in ('<!DOCTYPE export [<!ENTITY e "bogus">]>' + XML,
                        XML.replace('names="/Right/"', 'names="/Left/"')):
            with self.assertRaises(ValueError):
                self.result([('/Left/', 'A', [popup('10k')])], invalid)
