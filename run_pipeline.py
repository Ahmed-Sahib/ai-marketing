"""Build the complete assignment: python run_pipeline.py (real UCI data only)."""
from dataclasses import asdict
from contextlib import closing
from datetime import datetime, timezone
import importlib.metadata
import json
import sqlite3

import joblib

from src.creative import build_copy, draw_poster
from src.data import ARTIFACTS, DATA_PATH, FEATURES, clean_transactions, customer_features, download_data, file_sha256, load_transactions
from src.model import recommend_audience, train_segments
from src.simulation import Assumptions, simulate
from src.storage import save_campaign


def frame_markdown(frame):
    data = frame.copy()
    for col in data.select_dtypes("number"):
        data[col] = data[col].map(lambda x: f"{x:,.3f}" if isinstance(x, float) else f"{x:,}")
    return "| " + " | ".join(data.columns) + " |\n| " + " | ".join(["---"] * len(data.columns)) + " |\n" + "\n".join(
        "| " + " | ".join(str(v) for v in row) + " |" for row in data.itertuples(index=False, name=None))


def build():
    ARTIFACTS.mkdir(exist_ok=True)
    print("Loading original UCI workbook...", flush=True)
    path = download_data()
    raw = load_transactions(path)
    clean, audit = clean_transactions(raw)
    customers, snapshot = customer_features(clean)
    print(f"Training on {len(customers):,} customers...", flush=True)
    customers, profiles, evaluation, pipeline = train_segments(customers)
    audience, products, recommendation = recommend_audience(customers, profiles, clean)
    copy = build_copy(recommendation, products)
    for creative in copy:
        draw_poster(creative, ARTIFACTS / f"poster_{creative['variant']}.png")
    assumptions = Assumptions()
    responses, daily, summary = simulate(audience, assumptions)
    db = ARTIFACTS / "retail.sqlite"
    with closing(sqlite3.connect(db)) as con, con:
        # Rebuild analysis tables; retain historical campaign runs.
        for table, frame in [("customers", customers), ("segments", profiles),
                             ("products", products), ("model_evaluation", evaluation)]:
            frame.to_sql(table, con, if_exists="replace", index=False)
        con.execute("CREATE INDEX IF NOT EXISTS idx_customers_cluster ON customers(cluster)")
    run_id = save_campaign(db, assumptions, recommendation, responses, summary)
    for name, frame in [("customers", customers), ("segments", profiles), ("model_evaluation", evaluation),
                        ("audience", audience), ("products", products), ("synthetic_responses", responses),
                        ("campaign_daily", daily), ("campaign_summary", summary)]:
        frame.to_csv(ARTIFACTS / f"{name}.csv", index=False)
    joblib.dump(pipeline, ARTIFACTS / "kmeans_pipeline.joblib")
    versions = {name: importlib.metadata.version(name) for name in ["pandas", "numpy", "scikit-learn", "Pillow", "streamlit", "openpyxl", "joblib", "plotly"]}
    metadata = {
        "created_at": datetime.now(timezone.utc).isoformat(), "source": "UCI Online Retail, Daqing Chen (2015), CC BY 4.0, DOI:10.24432/C5BW33",
        "source_url": "https://archive.ics.uci.edu/dataset/352/online-retail",
        "source_sha256": file_sha256(path), "audit": audit, "snapshot": snapshot,
        "date_range": [str(clean["InvoiceDate"].min()), str(clean["InvoiceDate"].max())],
        "features": FEATURES, "selected_k": int(profiles.shape[0]),
        "silhouette": float(evaluation.loc[evaluation.k.eq(len(profiles)), "silhouette"].iloc[0]),
        "customers": len(customers), "gross_merchandise_revenue": float(clean.revenue.sum()),
        "recommendation": recommendation, "assumptions": asdict(assumptions),
        "default_run_id": run_id, "versions": versions,
    }
    (ARTIFACTS / "metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    (ARTIFACTS / "ad_copy.json").write_text(json.dumps(copy, indent=2), encoding="utf-8")
    ad_text = "# Advertising concepts\n\nFictional brand: The Little Finds Co. Classroom concepts; no live offers.\n\n"
    for item in copy:
        headline = item["headline"].replace("\n", " ")
        ad_text += f"## Variant {item['variant']}: {item['tone']}\n\n**{headline}**\n\n{item['body']}\n\nCTA: **{item['cta']}**\n\n![Poster {item['variant']}](poster_{item['variant']}.png)\n\n"
    (ARTIFACTS / "ad_copy.md").write_text(ad_text, encoding="utf-8")
    write_report(metadata, profiles, evaluation, products, summary, copy)
    print(json.dumps({"customers": len(customers), "k": len(profiles), "audience": len(audience), "run_id": run_id}, indent=2), flush=True)
    return metadata


def write_report(m, profiles, evaluation, products, summary, copy):
    a, r = m["assumptions"], m["recommendation"]
    removed = "\n".join(f"- {key.replace('_', ' ')}: {value:,}" for key, value in m["audit"].items())
    total = summary[["impressions", "clicks", "orders", "spend", "simulated_revenue"]].sum()
    ads = "\n\n".join(f"**Variant {c['variant']}** — {c['headline'].replace(chr(10), ' ')}\n\n{c['body']}\n\nCTA: {c['cta']}" for c in copy)
    report = f"""# From shopping habits to a simulated campaign

## Objective and completed work

This project is a marketing agent tool: a structured brief becomes a recommended audience, two advertising concepts, original posters and a synthetic campaign scenario. The main Agent workspace orchestrates these steps in one click and exports a campaign package. It includes a Streamlit dashboard, a persisted KMeans model, SQLite storage, CSV exports, template-based advertising text and two original Pillow posters. The workflow combines trained segmentation with explicit rules and templates; no language model is connected. No advertising is sent. No media API, including Higgsfield, is connected.

## Dataset and provenance

[UCI Online Retail](https://archive.ics.uci.edu/dataset/352/online-retail), Daqing Chen (2015), DOI [10.24432/C5BW33](https://doi.org/10.24432/C5BW33), licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The source records transactions for a UK online gift retailer during 2010–2011. Amounts are in GBP. The original workbook is retained in `data/Online Retail.xlsx`.

SHA-256: `{m['source_sha256']}`. Analysis purchase dates: {m['date_range'][0]} to {m['date_range'][1]}. These are historical observations, not current market data.

## Cleaning and customer features

The following audit is sequential: a row is counted only at its first exclusion step. Missing customer IDs are removed rather than invented. Cancellation invoices and nonpositive quantities/prices are excluded. Exact duplicate lines are removed. Merchandise codes must match five digits with an optional letter; postage, fees and manual adjustments are excluded. This operational rule may also omit unusual legitimate codes.

{removed}

There are **{m['customers']:,}** retained customers and **£{m['gross_merchandise_revenue']:,.2f}** in positive merchandise purchase value. Spend is **gross retained purchase value**, not net revenue: refunds and cancellations are excluded. The customer universe contains customers with retained positive purchases.

RFM features are calculated per customer, with reference date **{m['snapshot'][:10]}**, the day after the final retained purchase:

- Recency: days since the last retained purchase, using calendar days.
- Frequency: number of distinct retained invoices.
- Monetary: sum of quantity × unit price in retained merchandise rows.

Average order value, units and the last observed country are explanatory columns, not clustering features. No demographic attributes are inferred.

## Model and evaluation

The model applies `log1p` to RFM values, then StandardScaler and KMeans. The log transform reduces skew; standardization prevents monetary units dominating Euclidean distance. All customers are used for unsupervised fitting; there is no response target and therefore no supervised accuracy or sales prediction. KMeans uses `n_init=20` and seed 42.

Candidate k values 2–6 are compared using silhouette on a reproducible sample of at most 2,000 customers, following the [scikit-learn silhouette API](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.silhouette_score.html). The highest score selects **k={m['selected_k']}**, with silhouette **{m['silhouette']:.3f}**. Higher is better; this internal geometric score does not prove commercially useful or stable segments. It can favour broad partitions. A separate future-period study, cluster stability analysis and business review would strengthen validation.

{frame_markdown(evaluation)}

Segment names are descriptive rules applied after clustering. Cluster numbers are arbitrary. Feature columns below are medians, while total revenue is a sum.

{frame_markdown(profiles)}

## Suggested audience and products

Recommend **{r['segment']}**, filtered to **{r['country']}**, giving **{r['size']:,} customers**. Objective: {r['objective'].lower()}.

{r['rationale']}

The country restriction provides one market and currency context. It uses each customer's last recorded country. Contact details and marketing permission are absent, so the IDs are an analytical audience only. They cannot be uploaded to an advertising platform as a usable contact list.

Products are ranked by distinct buyers within this audience, with retained revenue as the tie-breaker. Popularity is historical association, not predicted demand or a causal recommendation.

{frame_markdown(products.head(5))}

## Advertising concepts and graphics

The fictional brand is **The Little Finds Co.** Copy is generated from explicit templates using an audience-popular product; no language model or media API is called. Both posters are 1080 × 1350 PNGs drawn in Pillow. The gift-box illustration is conceptual artwork and does not depict a particular product. Prices, discounts and present stock availability are not asserted.

{ads}

![Variant A](../artifacts/poster_A.png)

![Variant B](../artifacts/poster_B.png)

## Campaign design and explicit assumptions

This is a **synthetic classroom scenario**, not a forecast. Budget £{a['budget']:.2f}; CPM £{a['cpm']:.2f}; duration {a['days']} days; order value £{a['order_value']:.2f}; random seed {a['seed']}. Assumed click-through probabilities are {a['ctr_a']:.1%} for A and {a['ctr_b']:.1%} for B. Both use {a['conversion_rate']:.1%} order probability per click. None of these rates is estimated from UCI data. The dataset contains no ad impressions, clicks or campaign outcomes.

Customer IDs are randomly divided into disjoint A/B groups. The integer impression budget is floor(budget / CPM × 1,000), split equally across variants (one extra impression goes to A if needed). Multinomial draws distribute each variant's impressions across days and its assigned customers. Clicks are binomial draws conditional on impressions; orders are binomial draws conditional on clicks. Revenue is synthetic orders × assumed order value. Repeat impressions and repeat orders are allowed. Uniform allocation and independent fixed probabilities are simplifying assumptions; saturation, costs of goods, refunds, tax, seasonality and delivery constraints are omitted.

Expected clicks conditional on the impression allocation equal A impressions × {a['ctr_a']} plus B impressions × {a['ctr_b']}. Expected orders equal expected clicks × {a['conversion_rate']}. Random realizations vary with the seed. Raising B's assumed CTR can make B appear better by construction; the simulation cannot establish a real creative winner or causal lift.

## Realized synthetic results

{frame_markdown(summary)}

Combined: **{int(total['impressions']):,} synthetic impressions**, **{int(total['clicks']):,} clicks**, **{int(total['orders']):,} synthetic orders**, **£{total['spend']:,.2f} spend**, **£{total['simulated_revenue']:,.2f} simulated revenue**. These counts are generated data, not actual customer responses.

CTR = clicks / impressions; CVR = orders / clicks; CPC = spend / clicks; CPA = spend / orders; ROAS = simulated revenue / spend. Rates are fractions in the CSV. Undefined ratios are blank rather than zero. ROAS is not profit or ROI. Reach counts unique IDs shown at least one impression. Full per-customer/day fake responses and daily totals are exported and stored in SQLite with the assumptions and run ID `{m['default_run_id']}`.

## Architecture, reproducibility and limitations

`UCI workbook → audited purchases → RFM → log + scaler + KMeans → audience + products → copy + Pillow → synthetic campaign → SQLite + Streamlit`.

Run `python run_pipeline.py`, then `python -m streamlit run app.py`. The pipeline downloads the workbook only when missing and saves the preprocessing and clustering steps together. Re-running with the same data, package versions and seed reproduces the model and simulated counts; run IDs and creation timestamps intentionally change. Dashboard simulations append new runs. Model rebuilding refreshes analysis tables while preserving campaign history. Package versions are recorded in `artifacts/metadata.json`.

The historic and gift-focused dataset has limited generalizability. Gross spend overstates net value where returns occur. Wholesale buyers and large orders can influence clusters. Silhouette is internal validation only. No protected traits, propensity scores or real identities are inferred. Real campaign deployment would require permitted contact data, current inventory and a properly randomized live experiment.

## Conclusion

The assignment demonstrates customer segmentation and an auditable path to a marketing concept. It produces a specific retention audience and reproducible synthetic campaign outputs. Any performance differences reflect the chosen probabilities and random draws, not evidence that these ads increase sales.
"""
    report_path = ARTIFACTS.parent / "docs" / "assignment_report.md"
    report_path.parent.mkdir(exist_ok=True)
    report_path.write_text(report, encoding="utf-8")


if __name__ == "__main__":
    build()
