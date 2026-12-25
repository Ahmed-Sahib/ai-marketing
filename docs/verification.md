# Verification

- Original UCI workbook downloaded; SHA-256 recorded in artifacts/metadata.json.
- Real-data pipeline completed: 4,334 retained customers, two selected KMeans clusters, 1,496 customers in the suggested UK audience.
- All 11 unittest checks passed, including every dashboard page, one-click agent submission, zero-budget behavior, model serialization, selected-product campaign packaging, simulation determinism, budget/funnel constraints and SQLite roundtrips.
- Tests used temporary databases/output folders for test campaign runs.
- Streamlit preview served successfully. A real browser run of Build my campaign showed the completed plan, posters, ad copy, synthetic results and campaign download control.
- Both 1080 × 1350 posters visually inspected; image generation and packaging also verified in the workflow tests.
- Default synthetic totals: 50,000 impressions, 1,097 clicks, 39 orders; £300 spend and £1,170 simulated revenue. These are invented outcomes driven by the recorded assumptions.
- The restricted sandbox could not initialize Streamlit's local runtime; the full test suite and browser server passed with approved local runtime access.

Run `python -m unittest discover -s tests -v` to repeat the automated checks. The default report is refreshed from the saved analysis CSVs. Full source, original data, model and database are included in the submission archive; the virtual environment is excluded.

