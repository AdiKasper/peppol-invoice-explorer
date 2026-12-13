# Pre-publish tests

Use Python 3 and the OpenPeppol source checkout next to this project, or set
`PEPPOL_SOURCE` to its path. Its commit must equal the commit in
`dist/reference.js` (for 3.0.22: `38d693d71d28d813781323a6ca97324edcc4d239`).

```sh
git clone --branch 3.0.22 --depth 1 https://github.com/OpenPeppol/peppol-bis-invoice-3.git ../invoice-reference
python -m pip install -r tests/requirements.txt
python -m playwright install chromium
python -m unittest discover -s tests -v
```

Use `CHROMIUM_PATH` to select an installed Chromium binary if preferred. Tests
open the buildless `dist/index.html` directly. Set `SITE_TEST_URL` to an available
preview or published root URL to run the same browser suite there. A failed
browser test saves a Playwright trace under the system temp directory.

## Managed Sites runner

If the managed workspace cannot install a local Chromium binary, run
`python -m unittest discover -s tests -p test_reference.py -v` and run the
same browser assertions in the managed Sites preview using its supported
Playwright browser. Record both outcomes before publishing:

1. Invoice starts at 176 results without the XML root. Full structure shows
   278 plus the root, survives refresh, and toggles back to 176.
2. A pre-existing deep link to the structural root opens the root row.
3. BT-110 and BT-111 separately find the shared document-level VAT amount.
4. Credit Note still shows 276 results and its BT-3 points to
   `cbc:CreditNoteTypeCode`. R003 shows its description and, when expanded,
   the pinned source link.
