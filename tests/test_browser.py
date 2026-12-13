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

    def test_assertion_reading_guide(self):
        cases = [
            ('BR-02', 'INV-104', "normalize-space(cbc:ID) != ''"),
            ('PEPPOL-EN16931-R003', 'PO-42', 'cbc:BuyerReference or cac:OrderReference/cbc:ID'),
            ('BR-AE-08', '105', 'exists(//cac:InvoiceLine)'),
            ('BR-63', 'An empty value still counts as present', 'exists(@schemeID)'),
            ('BR-CO-16', 'exact conditions', 'exists(cbc:PrepaidAmount)'),
            ('BR-CL-08', 'complete test in the pinned source', 'Long assertion.'),
        ]
        self.page.set_viewport_size({'width': 390, 'height': 844})
        for rule, explanation, raw in cases:
            with self.subTest(rule=rule):
                self.page.goto(URL + '#' + urlencode({'section': 'rules', 'id': rule}), timeout=15000)
                card = self.page.locator('details[open]')
                guide = card.locator('.assertion-guide')
                self.assertLessEqual(len(guide.inner_text().split()), 35)
                self.assertTrue(guide.evaluate("""note =>
                    note.previousElementSibling === note.parentElement.querySelectorAll('pre')[1] &&
                    note.nextElementSibling.querySelector('a')?.textContent === 'Pinned assertion source'
                """))
                expect(card.locator('.assertion-guide')).to_contain_text(explanation)
                expect(card.locator('summary')).to_contain_text(rule)
                summary = self.page.locator('.rule-card summary')
                summary.focus()
                summary.press('Enter')
                expect(self.page.locator('.assertion-guide')).to_be_hidden()
                summary.press('Enter')
                expect(card.locator('.assertion-guide')).to_be_visible()
                self.assertLessEqual(self.page.evaluate('document.documentElement.scrollWidth'), 390)
                expect(card.locator('pre').last).to_contain_text(raw)
                expect(card.get_by_role('link', name='Pinned assertion source')).to_have_attribute(
                    'href', re.compile(r'/38d693d71d28d813781323a6ca97324edcc4d239/.+#L\d+$'))
