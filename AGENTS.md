# Peppol Invoice Explorer

For every fix, add a test that fails before the fix, then run the full suite before publishing. Do not publish on a failing or unrun suite; report the blocker instead. Use the pinned OpenPeppol sources as the test oracle, not the app's generated output.

- Run `python -m unittest discover -s tests -v`. The suite covers source-data parity and the browser experience in Playwright. See `tests/README.md` for setup and the managed Sites browser runner option.
- Keep Invoice and Credit Note paths distinct. An XML container or qualifier is not a BT/BG just because it has cardinality or appears above business fields. Do not delete the full syntax to simplify a view.
- Keep the release and sharing audience unchanged unless requested.
