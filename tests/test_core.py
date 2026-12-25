import json
from contextlib import closing
from pathlib import Path
import sqlite3
import tempfile
import unittest
import zipfile
import io

import joblib
import numpy as np
import pandas as pd
from pandas.testing import assert_frame_equal

from src.data import ARTIFACTS, FEATURES, clean_transactions, customer_features
from src.model import train_segments
from src.simulation import Assumptions, simulate
from src.storage import save_campaign
from src.agent import CampaignBrief, campaign_bundle, run_marketing_agent


class DataTests(unittest.TestCase):
    def test_cleaning_and_rfm_handle_returns_missing_ids_fees_and_duplicates(self):
        base = {"InvoiceNo": "100001", "StockCode": "12345", "Description": "Gift",
                "Quantity": 2, "InvoiceDate": "2011-12-01 10:00", "UnitPrice": 5.,
                "CustomerID": 12345., "Country": "United Kingdom"}
        rows = [base, base.copy(), {**base, "InvoiceNo": "C100001", "Quantity": -2},
                {**base, "CustomerID": None}, {**base, "Quantity": 0},
                {**base, "StockCode": "POST"},
                {**base, "InvoiceNo": "100002", "InvoiceDate": "2011-12-09", "Quantity": 1}]
        clean, audit = clean_transactions(pd.DataFrame(rows))
        self.assertEqual(len(clean), 2)
        self.assertEqual(sum(v for k, v in audit.items() if k not in ["raw_rows", "clean_rows"]) + audit["clean_rows"], audit["raw_rows"])
        customers, snapshot = customer_features(clean)
        self.assertEqual(customers.iloc[0]["frequency"], 2)
        self.assertEqual(customers.iloc[0]["monetary"], 15)
        self.assertEqual(customers.iloc[0]["recency"], 1)
        self.assertTrue(snapshot.startswith("2011-12-10"))

    def test_all_invalid_rows_fail_clearly(self):
        with self.assertRaisesRegex(ValueError, "Missing columns"):
            clean_transactions(pd.DataFrame({"wrong": [1]}))


class SimulationTests(unittest.TestCase):
    def setUp(self):
        self.audience = pd.DataFrame({"CustomerID": [str(n) for n in range(40)]})

    def test_reproducibility_budget_funnel_and_disjoint_assignment(self):
        a = Assumptions(budget=123.45, cpm=7.0)
        responses, daily, summary = simulate(self.audience, a)
        second, _, _ = simulate(self.audience, a)
        assert_frame_equal(responses, second)
        self.assertEqual(responses.impressions.sum(), int(a.budget / a.cpm * 1000))
        self.assertLessEqual(responses.spend.sum(), a.budget + 1e-8)
        self.assertTrue((responses.orders <= responses.clicks).all())
        self.assertTrue((responses.clicks <= responses.impressions).all())
        self.assertEqual(responses.groupby("CustomerID").variant.nunique().max(), 1)
        self.assertEqual(daily.clicks.sum(), responses.clicks.sum())
        self.assertAlmostEqual(summary.simulated_revenue.sum(), responses.orders.sum() * a.order_value)
        # Model features cannot influence the invented click probabilities.
        with_features = self.audience.assign(monetary=1e9, frequency=500, recency=0)
        third, _, _ = simulate(with_features, a)
        assert_frame_equal(responses, third)

    def test_zero_budget_and_zero_clicks_have_undefined_ratios(self):
        responses, _, summary = simulate(self.audience, Assumptions(budget=0))
        self.assertEqual(responses.impressions.sum(), 0)
        self.assertTrue(summary[["ctr", "cvr", "cpc", "cpa", "roas"]].isna().all().all())
        _, _, no_clicks = simulate(self.audience, Assumptions(ctr_a=0, ctr_b=0))
        self.assertEqual(no_clicks.clicks.sum(), 0)
        self.assertTrue(no_clicks.cpa.isna().all())

    def test_invalid_parameters_rejected(self):
        for options in [{"ctr_a": 1.1}, {"cpm": 0}, {"budget": -1}, {"budget": float("nan")}, {"days": 0}, {"seed": -1}]:
            with self.subTest(options=options), self.assertRaises(ValueError):
                simulate(self.audience, Assumptions(**options))

    def test_sqlite_history_roundtrip_and_constraints(self):
        assumptions = Assumptions()
        responses, _, summary = simulate(self.audience, assumptions)
        with tempfile.TemporaryDirectory() as directory:
            db = Path(directory) / "campaign.sqlite"
            first = save_campaign(db, assumptions, {"size": len(self.audience)}, responses, summary)
            second = save_campaign(db, assumptions, {"size": len(self.audience)}, responses, summary)
            self.assertNotEqual(first, second)
            with closing(sqlite3.connect(db)) as con, con:
                self.assertEqual(con.execute("SELECT COUNT(*) FROM campaigns").fetchone()[0], 2)
                stored = con.execute("SELECT SUM(clicks), SUM(orders) FROM responses WHERE run_id=?", (first,)).fetchone()
                self.assertEqual(stored, (int(responses.clicks.sum()), int(responses.orders.sum())))
                with self.assertRaises(sqlite3.IntegrityError):
                    con.execute("UPDATE responses SET clicks=impressions+1 WHERE run_id=?", (first,))


@unittest.skipUnless((ARTIFACTS / "metadata.json").exists(), "Build actual-data artifacts first")
class ActualArtifactTests(unittest.TestCase):
    def test_agent_builds_complete_campaign_for_selected_product(self):
        audience = pd.read_csv(ARTIFACTS / "audience.csv", dtype={"CustomerID": str})
        products = pd.read_csv(ARTIFACTS / "products.csv", dtype={"StockCode": str})
        metadata = json.loads((ARTIFACTS / "metadata.json").read_text())
        brief = CampaignBrief("Test campaign", products.iloc[1].StockCode)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            plan, folder, summary = run_marketing_agent(audience, products, metadata["recommendation"],
                                                       brief, Assumptions(budget=0), root / "runs", root / "test.sqlite")
            self.assertEqual(plan["copy"][0]["product"], products.iloc[1].Description.title())
            self.assertEqual(summary.impressions.sum(), 0)
            with zipfile.ZipFile(io.BytesIO(campaign_bundle(folder))) as zipped:
                self.assertIsNone(zipped.testzip())
                self.assertTrue({"campaign_plan.md", "campaign_plan.json", "poster_A.png", "poster_B.png",
                                 "audience.csv", "synthetic_responses.csv", "campaign_summary.csv"}.issubset(zipped.namelist()))

    def test_trained_pipeline_reproduces_labels_and_selected_k(self):
        customers = pd.read_csv(ARTIFACTS / "customers.csv", dtype={"CustomerID": str})
        model = joblib.load(ARTIFACTS / "kmeans_pipeline.joblib")
        np.testing.assert_array_equal(model.predict(customers[FEATURES]), customers.cluster)
        evaluation = pd.read_csv(ARTIFACTS / "model_evaluation.csv")
        meta = json.loads((ARTIFACTS / "metadata.json").read_text())
        self.assertEqual(meta["selected_k"], int(evaluation.sort_values("silhouette", ascending=False).iloc[0].k))
        self.assertEqual(meta["customers"], len(customers))
        audience = pd.read_csv(ARTIFACTS / "audience.csv", dtype={"CustomerID": str})
        self.assertTrue(audience.country.eq("United Kingdom").all())
        self.assertEqual(audience.cluster.nunique(), 1)
        self.assertTrue(set(audience.CustomerID).issubset(set(customers.CustomerID)))


if __name__ == "__main__":
    unittest.main()
