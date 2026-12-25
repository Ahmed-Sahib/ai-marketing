"""SQLite campaign history with a normalized run/response relationship."""
from dataclasses import asdict
from contextlib import closing
from datetime import datetime, timezone
import json
import sqlite3
from uuid import uuid4

import pandas as pd


def initialize_database(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path)) as con, con:
        con.execute("PRAGMA foreign_keys = ON")
        con.executescript("""
            CREATE TABLE IF NOT EXISTS campaigns (
                run_id TEXT PRIMARY KEY, created_at TEXT NOT NULL,
                assumptions_json TEXT NOT NULL, audience_json TEXT NOT NULL,
                summary_json TEXT NOT NULL, synthetic INTEGER NOT NULL CHECK(synthetic=1)
            );
            CREATE TABLE IF NOT EXISTS responses (
                run_id TEXT NOT NULL REFERENCES campaigns(run_id),
                CustomerID TEXT NOT NULL, variant TEXT NOT NULL, day INTEGER NOT NULL,
                impressions INTEGER NOT NULL CHECK(impressions>=0),
                clicks INTEGER NOT NULL CHECK(clicks>=0 AND clicks<=impressions),
                orders INTEGER NOT NULL CHECK(orders>=0 AND orders<=clicks),
                response TEXT NOT NULL, spend REAL NOT NULL,
                simulated_revenue REAL NOT NULL, synthetic INTEGER NOT NULL CHECK(synthetic=1),
                PRIMARY KEY (run_id, CustomerID, day)
            );
        """)


def save_campaign(path, assumptions, recommendation, responses, summary):
    initialize_database(path)
    run_id = uuid4().hex
    with closing(sqlite3.connect(path)) as con, con:
        con.execute("PRAGMA foreign_keys = ON")
        con.execute("INSERT INTO campaigns VALUES (?,?,?,?,?,1)", (
            run_id, datetime.now(timezone.utc).isoformat(), json.dumps(asdict(assumptions)),
            json.dumps(recommendation), summary.to_json(orient="records"),
        ))
        records = responses.copy()
        records.insert(0, "run_id", run_id)
        columns = ["run_id", "CustomerID", "variant", "day", "impressions", "clicks", "orders",
                   "response", "spend", "simulated_revenue", "synthetic"]
        con.executemany("INSERT INTO responses VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                        records[columns].itertuples(index=False, name=None))
    return run_id


def campaign_history(path):
    initialize_database(path)
    with closing(sqlite3.connect(path)) as con, con:
        return pd.read_sql_query("SELECT run_id, created_at, assumptions_json, summary_json FROM campaigns ORDER BY created_at DESC", con)
