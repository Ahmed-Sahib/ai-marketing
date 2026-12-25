"""KMeans over log-transformed, standardized RFM features; no response model."""
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler

from src.data import FEATURES


def train_segments(customers, seed=42, k_values=range(2, 7)):
    if len(customers) < 3:
        raise ValueError("At least three customers are needed for clustering.")
    x = customers[FEATURES]
    preprocessing = Pipeline([
        ("log1p", FunctionTransformer(np.log1p, feature_names_out="one-to-one")),
        ("scale", StandardScaler()),
    ])
    transformed = preprocessing.fit_transform(x)
    candidates, fitted = [], {}
    for k in k_values:
        if k >= len(customers):
            continue
        model = KMeans(n_clusters=k, n_init=20, random_state=seed)
        labels = model.fit_predict(transformed)
        if len(np.unique(labels)) < 2:
            continue
        score = silhouette_score(transformed, labels, sample_size=min(2000, len(x)), random_state=seed)
        candidates.append({"k": k, "silhouette": float(score), "inertia": float(model.inertia_)})
        fitted[k] = model
    if not candidates:
        raise ValueError("Customers have insufficient distinct shopping profiles for clustering.")
    evaluation = pd.DataFrame(candidates)
    best_k = int(evaluation.sort_values(["silhouette", "k"], ascending=[False, True]).iloc[0]["k"])
    pipeline = Pipeline([("preprocessing", preprocessing), ("kmeans", fitted[best_k])])
    result = customers.copy()
    result["cluster"] = pipeline.predict(x)
    profiles = result.groupby("cluster").agg(
        customers=("CustomerID", "size"), recency=("recency", "median"),
        frequency=("frequency", "median"), monetary=("monetary", "median"),
        total_revenue=("monetary", "sum"),
    ).reset_index()
    # Names are descriptive rules applied after clustering, never model targets.
    overall = customers[FEATURES].median()
    names = []
    for row in profiles.itertuples():
        recent = row.recency <= overall["recency"]
        frequent = row.frequency > overall["frequency"]
        valuable = row.monetary > overall["monetary"]
        if recent and frequent and valuable:
            label = "Active loyal customers"
        elif not recent and valuable:
            label = "Lapsed high spenders"
        elif recent:
            label = "Recent occasional buyers"
        else:
            label = "Dormant occasional buyers"
        names.append(f"{label} · {row.cluster}")
    profiles["segment"] = names
    result = result.merge(profiles[["cluster", "segment"]], on="cluster", validate="many_to_one")
    return result, profiles, evaluation, pipeline


def recommend_audience(customers, profiles, clean, country="United Kingdom"):
    eligible = customers[customers["country"].eq(country)]
    if eligible.empty:
        raise ValueError(f"No customers available in {country}.")
    # Transparent retention heuristic: frequent + valuable + recent.
    # Percentile ranks, equal weighting; not a learned propensity score.
    candidate = eligible.groupby("cluster").agg(
        eligible_customers=("CustomerID", "size"), recency=("recency", "median"),
        frequency=("frequency", "median"), monetary=("monetary", "median"),
    )
    candidate["priority_score"] = (
        candidate["frequency"].rank(pct=True) + candidate["monetary"].rank(pct=True)
        + candidate["recency"].rank(pct=True, ascending=False)
    ) / 3
    cluster = int(candidate.sort_values(["priority_score", "eligible_customers"], ascending=False).index[0])
    audience = eligible[eligible["cluster"].eq(cluster)].copy()
    purchases = clean[clean["CustomerID"].isin(audience["CustomerID"])]
    products = purchases.groupby(["StockCode", "Description"]).agg(
        buyers=("CustomerID", "nunique"), units=("Quantity", "sum"), revenue=("revenue", "sum"),
    ).reset_index().sort_values(["buyers", "revenue"], ascending=False).head(10)
    name = profiles.set_index("cluster").loc[cluster, "segment"]
    recommendation = {
        "cluster": cluster, "segment": name, "country": country, "size": len(audience),
        "objective": "Retention: encourage another merchandise purchase",
        "rationale": "Highest equal-weight percentile rank for median frequency, median gross spend and low recency among UK clusters. This is a marketing heuristic, not predicted response.",
        "eligibility": "Last recorded country is United Kingdom. Consent and contact details are unavailable; this audience is for the classroom simulation only.",
        "ranking": candidate.reset_index().to_dict(orient="records"),
    }
    return audience, products, recommendation
