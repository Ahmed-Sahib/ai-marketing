# Marketing Agent Studio — AI Marketing assignment

A complete marketing agent tool using **UCI Online Retail → RFM → KMeans → audience selection → advertising copy + Pillow graphics → synthetic campaign → SQLite + Streamlit**. Enter a structured brief in the Agent workspace and build a complete campaign concept with one click. The workflow combines trained segmentation with rules and templates; no language model is connected.

The trained model groups shopping habits. It does **not** predict campaign outcomes. Fake responses use chosen probabilities, a budget and a seeded random generator. Higgsfield and other media APIs are not connected.

## Start here

The completed analysis is in [docs/assignment_report.md](docs/assignment_report.md). Generated posters, ad copy, model, CSVs and database are in `artifacts/`. The original downloaded workbook is in `data/`.

Windows PowerShell, Python 3.12 recommended:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe run_pipeline.py
.\.venv\Scripts\python.exe -m streamlit run app.py
```

If the supplied artifacts are already present, skip `run_pipeline.py` to view them immediately. Open the local address printed by Streamlit, normally http://localhost:8501. `launch.ps1` also starts the supplied environment. The pipeline downloads the real UCI workbook only if missing; it never substitutes synthetic purchase data. If automatic downloading fails, download the original workbook from the source below and save it as `data/Online Retail.xlsx`.

For macOS/Linux, replace `.venv\Scripts\python.exe` with `.venv/bin/python`. Installation needs internet; using the completed artifacts does not. The UI uses local assets, and no API keys are required. `requirements-lock.txt` records the verified environment; `requirements.txt` gives supported version ranges.

## What to demonstrate

Start in **Agent workspace**: name the campaign, choose a historically popular product, enter budget and duration, inspect the simulation assumptions and click **Build my campaign**. The agent assembles the audience, text, posters and fake responses, saves the campaign in SQLite and produces a downloadable package. This structured brief is not a free-form natural-language agent.

1. **Overview:** explain the workflow and distinguish the real purchase history from fake ad responses.
2. **Customer segments:** inspect the scatter plot, profiles, cleaning audit and k comparison. RFM is log-transformed and standardized; k=2–6 is compared with sampled silhouette.
3. **Audience & products:** explain the explicit frequency/spend/recency ranking, UK filter and historically popular products. Customer IDs lack contact information and consent.
4. **Creative studio:** show two text variants and download the original 1080 × 1350 Pillow posters. The brand is fictional.
5. **Campaign simulator:** set budget, CPM, click rates, orders per click, order value, duration and seed; generate fake responses. New runs are saved in SQLite. Try setting both CTR assumptions equal to illustrate that changing the assumptions changes the results.
6. **Report & exports:** review methodology, limitations, source attribution and downloadable CSVs.

## Files

| File | Purpose |
| --- | --- |
| `app.py` | Agent workspace and six supporting dashboard pages |
| `run_pipeline.py` | Reproducible training, analysis, creative and default simulation |
| `src/data.py` | Download, cleaning audit, RFM features, provenance |
| `src/model.py` | KMeans selection, segment names, audience heuristic |
| `src/creative.py` | Explicit ad templates and Pillow artwork |
| `src/simulation.py` | Seeded synthetic impressions, clicks and orders |
| `src/storage.py` | SQLite run history and integrity constraints |
| `src/agent.py` | One-click workflow from structured brief to campaign package |
| `tests/` | Data, model, simulation, database and UI checks |
| `docs/assignment_report.md` | Generated submission report with actual results |
| `docs/presentation_notes.md` | Short demonstration script and questions |
| `artifacts/kmeans_pipeline.joblib` | Fitted preprocessing and KMeans model |
| `artifacts/retail.sqlite` | Analysis tables, campaign runs and fake responses |
| `artifacts/metadata.json` | Data hash, audit, settings and package versions |

## Verification

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

The model artifact should only be loaded from this trusted project; Python joblib artifacts are executable serialized objects. Rebuilding preserves campaign history but refreshes analysis CSVs and default outputs. Identical seeds/data/package versions reproduce counts; timestamps and run IDs differ. Dates and RFM calculations use the historical dataset reference date, not today's date.

## Source and interpretation

Daqing Chen (2015), [Online Retail, UCI Machine Learning Repository](https://archive.ics.uci.edu/dataset/352/online-retail), [DOI:10.24432/C5BW33](https://doi.org/10.24432/C5BW33), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Original transaction data are unchanged in the workbook; cleaning, aggregated features and derivative analysis are documented in the report.

Gross purchase value excludes refunds and cancellations, so it is not net revenue. Clustering is descriptive; silhouette is internal validation only. Copy is template-generated, not an LLM integration. Synthetic results cannot identify the best creative or establish sales lift. No real ads are sent.

