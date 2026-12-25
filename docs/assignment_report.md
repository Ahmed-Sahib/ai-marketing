# From shopping habits to a simulated campaign

## Objective and completed work

This project is a marketing agent tool: a structured brief becomes a recommended audience, two advertising concepts, original posters and a synthetic campaign scenario. The main Agent workspace orchestrates these steps in one click and exports a campaign package. It includes a Streamlit dashboard, a persisted KMeans model, SQLite storage, CSV exports, template-based advertising text and two original Pillow posters. The workflow combines trained segmentation with explicit rules and templates; no language model is connected. No advertising is sent. No media API, including Higgsfield, is connected.

## Dataset and provenance

[UCI Online Retail](https://archive.ics.uci.edu/dataset/352/online-retail), Daqing Chen (2015), DOI [10.24432/C5BW33](https://doi.org/10.24432/C5BW33), licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The source records transactions for a UK online gift retailer during 2010–2011. Amounts are in GBP. The original workbook is retained in `data/Online Retail.xlsx`.

SHA-256: `43465a06f2ccf7c8b5bd2892bc7defb52f97487934fe93b16ae4c3936424676d`. Analysis purchase dates: 2010-12-01 08:26:00 to 2011-12-09 12:50:00. These are historical observations, not current market data.

## Cleaning and customer features

The following audit is sequential: a row is counted only at its first exclusion step. Missing customer IDs are removed rather than invented. Cancellation invoices and nonpositive quantities/prices are excluded. Exact duplicate lines are removed. Merchandise codes must match five digits with an optional letter; postage, fees and manual adjustments are excluded. This operational rule may also omit unusual legitimate codes.

- raw rows: 541,909
- missing id date invoice: 135,080
- cancellation rows: 8,905
- nonpositive or invalid quantity price: 40
- duplicate rows: 5,192
- non merchandise rows: 1,833
- clean rows: 390,859

There are **4,334** retained customers and **£8,722,008.97** in positive merchandise purchase value. Spend is **gross retained purchase value**, not net revenue: refunds and cancellations are excluded. The customer universe contains customers with retained positive purchases.

RFM features are calculated per customer, with reference date **2011-12-10**, the day after the final retained purchase:

- Recency: days since the last retained purchase, using calendar days.
- Frequency: number of distinct retained invoices.
- Monetary: sum of quantity × unit price in retained merchandise rows.

Average order value, units and the last observed country are explanatory columns, not clustering features. No demographic attributes are inferred.

## Model and evaluation

The model applies `log1p` to RFM values, then StandardScaler and KMeans. The log transform reduces skew; standardization prevents monetary units dominating Euclidean distance. All customers are used for unsupervised fitting; there is no response target and therefore no supervised accuracy or sales prediction. KMeans uses `n_init=20` and seed 42.

Candidate k values 2–6 are compared using silhouette on a reproducible sample of at most 2,000 customers, following the [scikit-learn silhouette API](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.silhouette_score.html). The highest score selects **k=2**, with silhouette **0.431**. Higher is better; this internal geometric score does not prove commercially useful or stable segments. It can favour broad partitions. A separate future-period study, cluster stability analysis and business review would strengthen validation.

| k | silhouette | inertia |
| --- | --- | --- |
| 2 | 0.431 | 6,470.583 |
| 3 | 0.335 | 4,850.347 |
| 4 | 0.334 | 3,919.374 |
| 5 | 0.316 | 3,263.268 |
| 6 | 0.316 | 2,836.223 |

Segment names are descriptive rules applied after clustering. Cluster numbers are arbitrary. Feature columns below are medians, while total revenue is a sum.

| cluster | customers | recency | frequency | monetary | total_revenue | segment |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | 2,672 | 97.000 | 1.000 | 356.350 | 1,315,097.160 | Dormant occasional buyers · 0 |
| 1 | 1,662 | 17.000 | 6.000 | 2,035.680 | 7,406,911.810 | Active loyal customers · 1 |

## Suggested audience and products

Recommend **Active loyal customers · 1**, filtered to **United Kingdom**, giving **1,496 customers**. Objective: retention: encourage another merchandise purchase.

Highest equal-weight percentile rank for median frequency, median gross spend and low recency among UK clusters. This is a marketing heuristic, not predicted response.

The country restriction provides one market and currency context. It uses each customer's last recorded country. Contact details and marketing permission are absent, so the IDs are an analytical audience only. They cannot be uploaded to an advertising platform as a usable contact list.

Products are ranked by distinct buyers within this audience, with retained revenue as the tie-breaker. Popularity is historical association, not predicted demand or a causal recommendation.

| StockCode | Description | buyers | units | revenue |
| --- | --- | --- | --- | --- |
| 85123A | WHITE HANGING HEART T-LIGHT HOLDER | 468 | 30,200 | 82,377.000 |
| 22423 | REGENCY CAKESTAND 3 TIER | 459 | 8,438 | 96,379.150 |
| 47566 | PARTY BUNTING | 392 | 11,882 | 53,143.480 |
| 22086 | PAPER CHAIN KIT 50'S CHRISTMAS | 392 | 12,884 | 35,094.480 |
| 85099B | JUMBO BAG RED RETROSPOT | 382 | 38,284 | 70,315.370 |

## Advertising concepts and graphics

The fictional brand is **The Little Finds Co.** Copy is generated from explicit templates using an audience-popular product; no language model or media API is called. Both posters are 1080 × 1350 PNGs drawn in Pillow. The gift-box illustration is conceptual artwork and does not depict a particular product. Prices, discounts and present stock availability are not asserted.

**Variant A** — Little finds. Lovely moments.

Make everyday gifting feel special. Rediscover favourites like White Hanging Heart T-Light Holder and find something thoughtful for your next occasion.

CTA: Explore the collection

**Variant B** — A thoughtful little something.

A gift for them. A treat for you. Start with White Hanging Heart T-Light Holder, then discover more small delights for home and gifting.

CTA: Find your next favourite

![Variant A](../artifacts/poster_A.png)

![Variant B](../artifacts/poster_B.png)

## Campaign design and explicit assumptions

This is a **synthetic classroom scenario**, not a forecast. Budget £300.00; CPM £6.00; duration 7 days; order value £30.00; random seed 42. Assumed click-through probabilities are 2.0% for A and 2.5% for B. Both use 4.0% order probability per click. None of these rates is estimated from UCI data. The dataset contains no ad impressions, clicks or campaign outcomes.

Customer IDs are randomly divided into disjoint A/B groups. The integer impression budget is floor(budget / CPM × 1,000), split equally across variants (one extra impression goes to A if needed). Multinomial draws distribute each variant's impressions across days and its assigned customers. Clicks are binomial draws conditional on impressions; orders are binomial draws conditional on clicks. Revenue is synthetic orders × assumed order value. Repeat impressions and repeat orders are allowed. Uniform allocation and independent fixed probabilities are simplifying assumptions; saturation, costs of goods, refunds, tax, seasonality and delivery constraints are omitted.

Expected clicks conditional on the impression allocation equal A impressions × 0.02 plus B impressions × 0.025. Expected orders equal expected clicks × 0.04. Random realizations vary with the seed. Raising B's assumed CTR can make B appear better by construction; the simulation cannot establish a real creative winner or causal lift.

## Realized synthetic results

| variant | impressions | clicks | orders | reach | spend | simulated_revenue | ctr | cvr | cpc | cpa | roas |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A | 25,000 | 478 | 17 | 748 | 150.000 | 510.000 | 0.019 | 0.036 | 0.314 | 8.824 | 3.400 |
| B | 25,000 | 619 | 22 | 748 | 150.000 | 660.000 | 0.025 | 0.036 | 0.242 | 6.818 | 4.400 |

Combined: **50,000 synthetic impressions**, **1,097 clicks**, **39 synthetic orders**, **£300.00 spend**, **£1,170.00 simulated revenue**. These counts are generated data, not actual customer responses.

CTR = clicks / impressions; CVR = orders / clicks; CPC = spend / clicks; CPA = spend / orders; ROAS = simulated revenue / spend. Rates are fractions in the CSV. Undefined ratios are blank rather than zero. ROAS is not profit or ROI. Reach counts unique IDs shown at least one impression. Full per-customer/day fake responses and daily totals are exported and stored in SQLite with the assumptions and run ID `440702ebd78f45bbba1c989f0eea7fd0`.

## Architecture, reproducibility and limitations

`UCI workbook → audited purchases → RFM → log + scaler + KMeans → audience + products → copy + Pillow → synthetic campaign → SQLite + Streamlit`.

Run `python run_pipeline.py`, then `python -m streamlit run app.py`. The pipeline downloads the workbook only when missing and saves the preprocessing and clustering steps together. Re-running with the same data, package versions and seed reproduces the model and simulated counts; run IDs and creation timestamps intentionally change. Dashboard simulations append new runs. Model rebuilding refreshes analysis tables while preserving campaign history. Package versions are recorded in `artifacts/metadata.json`.

The historic and gift-focused dataset has limited generalizability. Gross spend overstates net value where returns occur. Wholesale buyers and large orders can influence clusters. Silhouette is internal validation only. No protected traits, propensity scores or real identities are inferred. Real campaign deployment would require permitted contact data, current inventory and a properly randomized live experiment.

## Conclusion

The assignment demonstrates customer segmentation and an auditable path to a marketing concept. It produces a specific retention audience and reproducible synthetic campaign outputs. Any performance differences reflect the chosen probabilities and random draws, not evidence that these ads increase sales.
