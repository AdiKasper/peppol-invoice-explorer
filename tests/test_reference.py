import json
import os
import re
import subprocess
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = Path(os.getenv('PEPPOL_SOURCE', ROOT.parent / 'invoice-reference')).resolve()
NS = {'x': 'urn:fdc:difi.no:2017:vefa:structure-1'}
ID = re.compile(r'\b(?:BT|BG)-\d+\b')


def syntax(path, base='', node=None):
    if node is None:
        node = ET.parse(path).getroot()
        if node.tag.endswith('}Structure'):
            node = node.find('x:Document', NS)
    tag = node.tag.split('}')[-1]
    name = node.findtext('x:Term', namespaces=NS)
    if tag == 'Include':
        yield from syntax(path.parent / (name or node.text).strip(), base)
        return
    key = base + '/' + ('@' if tag == 'Attribute' else '') + name
    refs = node.findall("x:Reference[@type='BUSINESS_TERM']", NS)
    terms = sorted({term for ref in refs for term in ID.findall(ref.text or '')})
    yield key, terms
    for child in node:
        if child.tag.split('}')[-1] in {'Element', 'Attribute', 'Include'}:
            yield from syntax(path, key, child)


class ReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        payload = (ROOT / 'dist/reference.js').read_text(encoding='utf-8')
        cls.data = json.loads(payload.strip().split('=', 1)[1].removesuffix(';'))
        if not SRC.is_dir():
            raise AssertionError('Missing pinned source. See tests/README.md.')

    def test_extracted_paths_and_individual_ids_match_pinned_source(self):
        self.assertEqual(subprocess.check_output(
            ['git', '-C', str(SRC), 'rev-parse', 'HEAD'], text=True
        ).strip(), self.data['commit'])
        for mode, document, count in [('fields', 'ubl-invoice', 278),
                                      ('creditnotes', 'ubl-creditnote', 276)]:
            with self.subTest(document=document):
                expected = list(syntax(SRC / 'structure/syntax' / (document + '.xml')))
                actual = [(r['path'], sorted(r['terms'])) for r in self.data[mode]]
                self.assertEqual(len({path for path, _ in actual}), count)
                self.assertEqual(actual, expected)

    def test_invoice_semantic_scope_and_root(self):
        fields = self.data['fields']
        self.assertEqual(fields[0]['path'], '/ubl:Invoice')
        self.assertEqual(fields[0]['terms'], [])
        self.assertEqual(sum(bool(f['terms']) for f in fields), 176)
        row = next(f for f in fields if f['path'] == '/ubl:Invoice/cac:TaxTotal/cbc:TaxAmount')
        self.assertEqual(row['terms'], ['BT-110', 'BT-111'])
