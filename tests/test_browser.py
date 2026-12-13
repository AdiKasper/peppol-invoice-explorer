import os
import re
import tempfile
import unittest
from pathlib import Path
from urllib.parse import urlencode

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
URL = os.getenv('SITE_TEST_URL', (ROOT / 'dist/index.html').as_uri())


class BrowserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.playwright = sync_playwright().start()
        cls.addClassCleanup(cls.playwright.stop)
        cls.browser = cls.playwright.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH'))
        cls.addClassCleanup(cls.browser.close)

    def setUp(self):
        self.context = self.browser.new_context()
        self.addCleanup(self.context.close)
        self.context.tracing.start(screenshots=True, snapshots=True)
        self.page = self.context.new_page()
        self.page.set_default_timeout(3000)

    def run(self, result=None):
        self.test_result = result
        return super().run(result)

    def tearDown(self):
        result = self.test_result
        failed = result and any(t is self for t, _ in result.failures + result.errors)
        if failed:
            trace = Path(tempfile.mkdtemp(prefix='peppol-playwright-')) / (self._testMethodName + '.zip')
            self.context.tracing.stop(path=trace)
            print(f'Failure trace: {trace}', flush=True)
        else:
            self.context.tracing.stop()

    def test_invoice_default_and_full_structure(self):
        self.page.goto(URL)
        expect(self.page.locator('#count')).to_have_text(re.compile(r'^176 results'))
        root = self.page.locator('summary').filter(has_text=re.compile(r'^ubl:Invoice'))
        expect(root).to_have_count(0)
        self.page.get_by_role('checkbox', name='Show full UBL structure').check()
        expect(self.page.locator('#count')).to_have_text(re.compile(r'^278 results'))
        expect(root).to_have_count(1)
        self.page.reload()
        expect(self.page.get_by_role('checkbox', name='Show full UBL structure')).to_be_checked()
        self.page.get_by_role('checkbox', name='Show full UBL structure').uncheck()
        expect(self.page.locator('#count')).to_have_text(re.compile(r'^176 results'))

    def test_legacy_link_to_structural_root_still_opens(self):
        self.page.goto(URL + '#' + urlencode({'section': 'fields', 'id': '/ubl:Invoice'}))
        expect(self.page.locator('details[open] summary')).to_contain_text('ubl:Invoice')

    def test_each_id_on_shared_path_is_searchable(self):
        self.page.goto(URL)
        query = self.page.get_by_role('searchbox', name='Find an invoice field')
        for term in ('BT-110', 'BT-111'):
            query.fill(term)
            expect(self.page.locator('summary')).to_contain_text('/ubl:Invoice/cac:TaxTotal/cbc:TaxAmount')

    def test_credit_note_and_rule_descriptions(self):
        self.page.goto(URL)
        self.page.get_by_role('button', name='Credit Note fields').click()
        expect(self.page.locator('#count')).to_have_text(re.compile(r'^276 results'))
        self.page.get_by_role('searchbox', name='Find a credit note field').fill('BT-3')
        expect(self.page.locator('summary')).to_contain_text('cbc:CreditNoteTypeCode')
        self.page.get_by_role('button', name='Validation rules').click()
        self.page.get_by_role('searchbox', name='Find a rule').fill('PEPPOL-EN16931-R003')
        card = self.page.locator('summary')
        expect(card).to_contain_text('A buyer reference or purchase order reference')
        card.click()
        expect(self.page.get_by_role('link', name='Pinned assertion source')).to_be_visible()

    def test_document_number_rule_links(self):
        for section, root in [('fields', 'Invoice'), ('creditnotes', 'CreditNote')]:
            with self.subTest(document=root):
                path = f'/ubl:{root}/cbc:ID'
                self.page.goto(URL + '#' + urlencode({'section': section, 'id': path}), timeout=15000)
                card = self.page.locator('details[open]')
                expect(card.locator('summary')).to_contain_text('BT-1')
                self.assertEqual(card.locator('[data-jump="rules"]').all_text_contents(), ['BR-02'])
