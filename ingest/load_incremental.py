import argparse
import os
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, inspect, text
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
ORDERS_FILE = "olist_orders_dataset.csv"
CHILD_FILES = {
    "order_items": "olist_order_items_dataset.csv",
    "order_payments": "olist_order_payments_dataset.csv",
    "order_reviews": "olist_order_reviews_dataset.csv",
}


def read(name):
    return pd.read_csv(DATA_DIR / name, dtype=str)


def load_batch(table, df, order_ids):
    """Idempotent: hapus baris batch ini dulu, lalu insert ulang."""
    with engine.begin() as conn:
        if inspect(conn).has_table(table, schema="raw"):
            conn.execute(
                text(f"DELETE FROM raw.{table} WHERE order_id = ANY(:ids)"),
                {"ids": order_ids},
            )
        df.to_sql(table, conn, schema="raw", if_exists="append", index=False)


def main(start, end):
    orders = read(ORDERS_FILE)
    orders["_day"] = orders["order_purchase_timestamp"].str[:10]
    children = {t: read(f) for t, f in CHILD_FILES.items()}

    total_orders = 0
    for day in pd.date_range(start, end).strftime("%Y-%m-%d"):
        day_orders = orders[orders["_day"] == day]
        if day_orders.empty:
            continue

        ids = day_orders["order_id"].tolist()
        loaded_at = pd.Timestamp.now(tz="UTC")

        batch = day_orders.drop(columns="_day").copy()
        batch["_ingested_at"] = loaded_at
        load_batch("orders", batch, ids)

        for table, df in children.items():
            part = df[df["order_id"].isin(ids)].copy()
            part["_ingested_at"] = loaded_at
            load_batch(table, part, ids)

        total_orders += len(batch)
        print(f"{day}: {len(batch)} order")

    print(f"Selesai. Total order di-load: {total_orders}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--start", required=True, help="YYYY-MM-DD")
    parser.add_argument("--end", required=True, help="YYYY-MM-DD")
    args = parser.parse_args()
    main(args.start, args.end)