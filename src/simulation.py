"""Synthetic impression/click/order counts driven entirely by stated assumptions."""
from dataclasses import asdict, dataclass
import math

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class Assumptions:
    budget: float = 300.0
    cpm: float = 6.0
    ctr_a: float = 0.02
    ctr_b: float = 0.025
    conversion_rate: float = 0.04
    order_value: float = 30.0
    days: int = 7
    seed: int = 42

    def validate(self):
        for key in ["budget", "cpm", "order_value", "ctr_a", "ctr_b", "conversion_rate"]:
            if not math.isfinite(getattr(self, key)):
                raise ValueError(f"{key} must be finite.")
        if self.budget < 0 or self.cpm <= 0 or self.order_value < 0:
            raise ValueError("Budget and order value must be nonnegative; CPM must be positive.")
        if not 1 <= self.days <= 90 or int(self.days) != self.days:
            raise ValueError("Days must be an integer from 1 to 90.")
        if not isinstance(self.seed, int) or not 0 <= self.seed <= 2**32 - 1:
            raise ValueError("Seed must be an integer from 0 to 2^32 - 1.")
        if any(not 0 <= p <= 1 for p in [self.ctr_a, self.ctr_b, self.conversion_rate]):
            raise ValueError("All probabilities must be between 0 and 1.")
        if self.budget / self.cpm * 1000 > 10_000_000:
            raise ValueError("Choose a budget/CPM combination of at most ten million impressions.")


def simulate(audience, assumptions=Assumptions()):
    assumptions.validate()
    ids = np.array(sorted(audience["CustomerID"].astype(str).unique()))
    if len(ids) < 2:
        raise ValueError("At least two eligible customers are required for the A/B simulation.")
    rng = np.random.default_rng(assumptions.seed)
    rng.shuffle(ids)
    groups = dict(zip(["A", "B"], np.array_split(ids, 2)))
    total = math.floor(assumptions.budget / assumptions.cpm * 1000)
    rows = []
    for index, (variant, members) in enumerate(groups.items()):
        impressions = total // 2 + (total % 2 if index == 0 else 0)
        daily = rng.multinomial(impressions, np.full(assumptions.days, 1 / assumptions.days))
        ctr = assumptions.ctr_a if variant == "A" else assumptions.ctr_b
        for day, count in enumerate(daily, 1):
            shown = rng.multinomial(count, np.full(len(members), 1 / len(members)))
            clicks = rng.binomial(shown, ctr)
            orders = rng.binomial(clicks, assumptions.conversion_rate)
            for customer, views, click, order in zip(members, shown, clicks, orders):
                rows.append({"CustomerID": customer, "variant": variant, "day": day,
                             "impressions": int(views), "clicks": int(click), "orders": int(order),
                             "response": "synthetic order" if order else "synthetic click" if click else "no synthetic click" if views else "not shown",
                             "spend": float(views * assumptions.cpm / 1000),
                             "simulated_revenue": float(order * assumptions.order_value),
                             "synthetic": True})
    responses = pd.DataFrame(rows)
    daily = responses.groupby(["day", "variant"], as_index=False)[
        ["impressions", "clicks", "orders", "spend", "simulated_revenue"]].sum()
    summary = summarize(responses)
    return responses, daily, summary


def summarize(responses):
    summaries = []
    for variant, group in responses.groupby("variant"):
        impressions, clicks, orders = (int(group[c].sum()) for c in ["impressions", "clicks", "orders"])
        spend, revenue = float(group["spend"].sum()), float(group["simulated_revenue"].sum())
        summaries.append({"variant": variant, "impressions": impressions, "clicks": clicks,
                          "orders": orders, "reach": int(group.loc[group["impressions"].gt(0), "CustomerID"].nunique()),
                          "spend": spend, "simulated_revenue": revenue,
                          "ctr": clicks / impressions if impressions else None,
                          "cvr": orders / clicks if clicks else None,
                          "cpc": spend / clicks if clicks else None,
                          "cpa": spend / orders if orders else None,
                          "roas": revenue / spend if spend else None})
    return pd.DataFrame(summaries)
