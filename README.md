# Peppol Invoice Explorer

An independent lookup for Peppol BIS Billing 3.0.22 (UBL 2.1 Invoice and Credit Note). It shows the XML paths, business-term IDs, cardinalities, reference rules and code lists. It does not validate live XML or handle SAP mappings.

[Live Explorer](https://peppol-invoice-explorer.mythicalbum64.chatgpt.site)

## Project history

1. Indexed the official Invoice syntax and UBL validation material, with source links.
2. Added all 276 Credit Note paths without replacing the Invoice view.
3. Replaced generic validation context labels with searchable rule descriptions.
4. Made 176 Invoice BT/BG-linked rows the default, with all 278 under **Show full UBL structure**. Split comma-joined BT/BG IDs so each can be searched; added regression tests and the pre-publish rule in AGENTS.md.

The current site pins OpenPeppol commit `38d693d71d28d813781323a6ca97324edcc4d239`. The site remains hosted separately; pushing to this repo does not deploy it. The original managed Sites source repository and the upstream OpenPeppol repo are not targets for GitHub changes.

## Reproduce the reference locally

This repository intentionally contains the app code, not OpenPeppol's generated extract or the hosted site's deployment settings. Keep `dist/reference.js` local. No affiliation with or endorsement by OpenPeppol is implied. Upstream material remains subject to its respective terms.

1. Clone [OpenPeppol's repository](https://github.com/OpenPeppol/peppol-bis-invoice-3/tree/3.0.22) to `../invoice-reference`, pin tag `3.0.22`, and verify the full commit above.
2. Download the [OASIS UBL 2.1 distribution](https://docs.oasis-open.org/ubl/os-UBL-2.1/). Place its `xsd/maindoc` and `xsd/common` directories under `/tmp/peppol-ubl/`; on Windows use WSL for these paths.
3. Install Python's `lxml` package and run `python extract.py` from the repo root. Open `dist/index.html`.
4. Follow [the test setup](tests/README.md). Add a failing regression test first for each fix, then run the full suite before publishing.

## Release updates

Check [OpenPeppol releases](https://github.com/OpenPeppol/peppol-bis-invoice-3/releases) and [the mandatory-date timetable](https://peppol.org/documentation/technical-documentation/post-award-documentation/). A new release is not automatically in force. Review the relevant diffs, update the pin and release fixtures together, regenerate locally, run tests, and publish only when approved.
