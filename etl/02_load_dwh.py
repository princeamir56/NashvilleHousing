"""
02_load_dwh.py
Load the PostgreSQL Data Warehouse using pygramETL.

Course requirements:
- PostgreSQL is mandatory
- ETL must be implemented with pygramETL (Extract / Transform / Load)

This script supports:
- initial mode (full load)
- incremental mode ("excellence" bonus): only loads rows where UniqueID > last_unique_id (stored in dwh.etl_audit)
"""

from __future__ import annotations
import argparse
import os
from typing import Dict, Any, Iterable

import pandas as pd
import psycopg2
from dotenv import load_dotenv

import pygrametl
from pygrametl import ConnectionWrapper
from pygrametl.datasources import CSVSource
from pygrametl.tables import Dimension, CachedDimension, FactTable


def get_pg_conn() -> psycopg2.extensions.connection:
    load_dotenv()
    host = os.getenv("PGHOST", "localhost")
    port = int(os.getenv("PGPORT", "5432"))
    db = os.getenv("PGDATABASE", "nashville_dwh")
    user = os.getenv("PGUSER", "postgres")
    pw = os.getenv("PGPASSWORD", "prince")
    return psycopg2.connect(host=host, port=port, dbname=db, user=user, password=pw)


def read_last_unique_id(cw: ConnectionWrapper, pipeline_name: str) -> int:
    cw.execute("SELECT last_unique_id FROM dwh.etl_audit WHERE pipeline_name=%s", (pipeline_name,))
    row = cw.fetchone()
    return int(row[0]) if row else 0


def write_audit(cw: ConnectionWrapper, pipeline_name: str, last_unique_id: int, row_count: int, notes: str = "") -> None:
    cw.execute(
        """
        INSERT INTO dwh.etl_audit(pipeline_name, last_unique_id, last_row_count, last_run_ts, notes)
        VALUES (%s, %s, %s, NOW(), %s)
        ON CONFLICT (pipeline_name)
        DO UPDATE SET
            last_unique_id = EXCLUDED.last_unique_id,
            last_row_count = EXCLUDED.last_row_count,
            last_run_ts = NOW(),
            notes = EXCLUDED.notes
        """,
        (pipeline_name, last_unique_id, row_count, notes),
    )


def load_dim_date(cw: ConnectionWrapper, dim_date_csv: str) -> None:
    """
    Load DimDate from dim_date.csv.

    The natural key is date_key (SaleDateKey).
    """
    dimdate = Dimension(
        name="dwh.dim_date",
        key="date_key",
        attributes=["full_date", "day", "month", "month_name", "quarter", "year", "day_name"],
        lookupatts=["date_key"],
    )

    # CSV dim_date: SaleDate, SaleDateKey, SaleYear, SaleQuarter, SaleMonth, SaleDay, MonthName, DayName
    df = pd.read_csv(dim_date_csv)
    for _, r in df.iterrows():
        row = {
            "date_key": int(r["SaleDateKey"]),
            "full_date": str(r["SaleDate"])[:10],
            "day": int(r["SaleDay"]),
            "month": int(r["SaleMonth"]),
            "month_name": str(r["MonthName"]),
            "quarter": int(r["SaleQuarter"]),
            "year": int(r["SaleYear"]),
            "day_name": str(r["DayName"]),
        }
        dimdate.ensure(row)

    cw.commit()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", required=True, help="Cleaned CSV (data/clean/nashville_clean.csv)")
    parser.add_argument("--dim-date", required=True, help="DimDate CSV (data/clean/dim_date.csv)")
    parser.add_argument("--mode", choices=["initial", "incremental"], default="initial")
    parser.add_argument("--pipeline-name", default="nashville_sales")
    args = parser.parse_args()

    conn = get_pg_conn()
    cw = ConnectionWrapper(conn)
    pygrametl.setdefaulttargetconnection = getattr(pygrametl, "setdefaulttargetconnection", None)
    if pygrametl.setdefaulttargetconnection:
        pygrametl.setdefaulttargetconnection(cw)
    else:
        # Compatibility for pygramETL versions where setdefaulttargetconnection does not exist
        pygrametl._defaulttargetconnection = cw

    # 1) Load DimDate (idempotent via ensure)
    load_dim_date(cw, args.dim_date)

    # 2) Define dimensions (surrogate keys) and the fact table
    dim_property = CachedDimension(
        name="dwh.dim_property",
        key="property_key",
        attributes=["parcel_id", "land_use", "acreage", "year_built", "bedrooms", "full_bath", "half_bath"],
        lookupatts=["parcel_id"],
        prefill=True,
    )

    dim_location = CachedDimension(
        name="dwh.dim_location",
        key="location_key",
        attributes=["property_street", "property_city", "tax_district"],
        lookupatts=["property_street", "property_city", "tax_district"],
        prefill=True,
    )

    dim_owner = CachedDimension(
        name="dwh.dim_owner",
        key="owner_key",
        attributes=["owner_name", "owner_street", "owner_city", "owner_state"],
        lookupatts=["owner_name", "owner_street", "owner_city", "owner_state"],
        prefill=True,
    )

    dim_vacant = CachedDimension(
        name="dwh.dim_vacant",
        key="vacant_key",
        attributes=["sold_as_vacant"],
        lookupatts=["sold_as_vacant"],
        prefill=True,
    )

    fact_sales = FactTable(
        name="dwh.fact_sales",
        keyrefs=["unique_id", "date_key", "property_key", "location_key", "owner_key", "vacant_key", "legal_reference"],
        measures=["sale_price", "land_value", "building_value", "total_value", "price_per_acre"],
    )

    # 3) Incremental mode: read the last loaded UniqueID
    last_unique_id = 0
    if args.mode == "incremental":
        last_unique_id = read_last_unique_id(cw, args.pipeline_name)

    # 4) Extract: read the cleaned CSV
    # Note: CSVSource yields a dict per row
    source = CSVSource(open(args.csv, "r", encoding="utf-8"), delimiter=",")
    inserted = 0
    max_unique_id_seen = last_unique_id

    for row in source:
        # CSV keys match the cleaned file column names
        uid = int(float(row["UniqueID"]))  # parfois lu en string/float
        if args.mode == "incremental" and uid <= last_unique_id:
            continue

        # Lightweight transformations (formatting / column mapping)
        date_key = int(row["SaleDateKey"])

        property_row = {
            "parcel_id": row["ParcelID"],
            "land_use": row.get("LandUse") or None,
            "acreage": row.get("Acreage") or None,
            "year_built": row.get("YearBuilt") or None,
            "bedrooms": row.get("Bedrooms") or None,
            "full_bath": row.get("FullBath") or None,
            "half_bath": row.get("HalfBath") or None,
        }
        property_key = dim_property.ensure(property_row)

        location_row = {
            "property_street": row.get("PropertyStreet") or None,
            "property_city": row.get("PropertyCity") or None,
            "tax_district": row.get("TaxDistrict") or None,
        }
        location_key = dim_location.ensure(location_row)

        owner_row = {
            "owner_name": row.get("OwnerName") or None,
            "owner_street": row.get("OwnerStreet") or None,
            "owner_city": row.get("OwnerCity") or None,
            "owner_state": row.get("OwnerState") or None,
        }
        owner_key = dim_owner.ensure(owner_row)

        vacant_row = {"sold_as_vacant": row.get("SoldAsVacant") or "Unknown"}
        vacant_key = dim_vacant.ensure(vacant_row)

        fact_row = {
            "unique_id": uid,
            "date_key": date_key,
            "property_key": property_key,
            "location_key": location_key,
            "owner_key": owner_key,
            "vacant_key": vacant_key,
            "legal_reference": row.get("LegalReference") or None,
            "sale_price": row.get("SalePrice") or None,
            "land_value": row.get("LandValue") or None,
            "building_value": row.get("BuildingValue") or None,
            "total_value": row.get("TotalValue") or None,
            "price_per_acre": row.get("PricePerAcre") or None,
        }

        fact_sales.insert(fact_row)
        inserted += 1
        if uid > max_unique_id_seen:
            max_unique_id_seen = uid

        # Periodic commits (reduce memory footprint and improve crash safety)
        if inserted % 5000 == 0:
            cw.commit()
            print(f"[INFO] Inserted {inserted:,} fact rows...")

    cw.commit()
    write_audit(cw, args.pipeline_name, max_unique_id_seen, inserted, notes=f"mode={args.mode}")
    cw.commit()
    print(f"[OK] Finished. Inserted {inserted:,} rows into dwh.fact_sales. last_unique_id={max_unique_id_seen}")

    conn.close()


if __name__ == "__main__":
    main()
