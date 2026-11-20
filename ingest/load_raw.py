import os
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

load_dotenv()

url = URL.create(
    "postgresql+psycopg2",
    username=os.getenv("PG_USER"),
    password=os.getenv("PG_PASSWORD"),
    host=os.getenv("PG_HOST"),
    port=int(os.getenv("PG_PORT")),
    database=os.getenv("PG_DB"),
)
engine = create_engine(url)

DATA_DIR = Path("data/raw")

with engine.begin() as conn:
    conn.execute(text("CREATE SCHEMA IF NOT EXISTS raw"))

for csv in sorted(DATA_DIR.glob("*.csv")):
    table = csv.stem.replace("olist_", "").replace("_dataset", "")
    # Layer raw: semua kolom disimpan sebagai teks, di-cast nanti di staging
    df = pd.read_csv(csv, dtype=str)
    df["_ingested_at"] = pd.Timestamp.now(tz="UTC")
    df.to_sql(table, engine, schema="raw", if_exists="replace",
              index=False, chunksize=10000)
    print(f"{table}: {len(df)} baris")