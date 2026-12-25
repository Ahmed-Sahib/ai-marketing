"""Download the original UCI workbook and construct an auditable RFM table."""
from pathlib import Path
import hashlib
import io
import urllib.request
import zipfile

import pandas as pd

DATA_URL = "https://archive.ics.uci.edu/static/public/352/online+retail.zip"
SOURCE_URL = "https://archive.ics.uci.edu/dataset/352/online-retail"
ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data" / "Online Retail.xlsx"
ARTIFACTS = ROOT / "artifacts"
FEATURES = ["recency", "frequency", "monetary"]


def download_data(path=DATA_PATH):
    path = Path(path)
    if path.exists():
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(DATA_URL, headers={"User-Agent": "RetailLabAssignment/1.0"})
    with urllib.request.urlopen(request, timeout=120) as response:
        archive = response.read()
    with zipfile.ZipFile(io.BytesIO(archive)) as zipped:
        workbook = next(n for n in zipped.namelist() if n.lower().endswith(".xlsx"))
        temporary = path.with_suffix(".download")
        temporary.write_bytes(zipped.read(workbook))
        temporary.replace(path)
    return path


def load_transactions(path=DATA_PATH):
    return pd.read_excel(path, engine="openpyxl", dtype={"InvoiceNo": str, "StockCode": str})


def clean_transactions(raw):
    required = {"InvoiceNo", "StockCode", "Description", "Quantity", "InvoiceDate", "UnitPrice", "CustomerID", "Country"}
    if not required.issubset(raw.columns):
        raise ValueError(f"Missing columns: {sorted(required - set(raw.columns))}")
    df = raw.copy()
    audit = {"raw_rows": int(len(df))}
    df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"], errors="coerce", format="mixed")
    for col in ["Quantity", "UnitPrice", "CustomerID"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    def remove(mask, reason):
        nonlocal df
        audit[reason] = int(mask.sum())
        df = df.loc[~mask].copy()

    remove(df["CustomerID"].isna() | df["InvoiceDate"].isna() | df["InvoiceNo"].isna(), "missing_id_date_invoice")
    remove(df["InvoiceNo"].astype(str).str.upper().str.startswith("C"), "cancellation_rows")
    remove(~(df["Quantity"].gt(0) & df["UnitPrice"].gt(0)), "nonpositive_or_invalid_quantity_price")
    remove(df.duplicated(), "duplicate_rows")
    # Standard merchandise stock codes; exclude postage, manual adjustments and fees.
    remove(~df["StockCode"].astype(str).str.fullmatch(r"\d{5}[A-Za-z]?"), "non_merchandise_rows")
    df["CustomerID"] = df["CustomerID"].astype("int64").astype(str)
    df["Description"] = df["Description"].fillna("Unnamed product").str.strip()
    df["Country"] = df["Country"].fillna("Unknown")
    df["revenue"] = df["Quantity"] * df["UnitPrice"]
    audit["clean_rows"] = int(len(df))
    if df.empty:
        raise ValueError("No usable merchandise purchases remain after cleaning.")
    return df, audit


def customer_features(clean):
    snapshot = clean["InvoiceDate"].max().normalize() + pd.Timedelta(days=1)
    customers = clean.groupby("CustomerID").agg(
        last_purchase=("InvoiceDate", "max"), frequency=("InvoiceNo", "nunique"),
        monetary=("revenue", "sum"), units=("Quantity", "sum"),
    )
    customers["recency"] = (snapshot - customers["last_purchase"].dt.normalize()).dt.days
    customers["average_order_value"] = customers["monetary"] / customers["frequency"]
    # Last observed country, deterministic even if a customer changes country.
    countries = clean.sort_values(["InvoiceDate", "InvoiceNo"]).groupby("CustomerID")["Country"].last()
    customers["country"] = countries
    return customers.reset_index(), snapshot.isoformat()


def file_sha256(path):
    with open(path, "rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()
