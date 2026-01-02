"""
01_clean_data.py
Clean and prepare the NashvilleHousing dataset using Pandas.

Course requirement: data cleaning must be performed with Pandas.
"""

from __future__ import annotations
import argparse
import os
import pandas as pd
import numpy as np


def normalize_vacant(x) -> str:
    """Normalize SoldAsVacant to Yes/No/Unknown."""
    if pd.isna(x):
        return "Unknown"
    s = str(x).strip().upper()
    if s in {"Y", "YES", "TRUE", "T", "1"}:
        return "Yes"
    if s in {"N", "NO", "FALSE", "F", "0"}:
        return "No"
    s2 = str(x).strip()
    return s2.title() if s2 else "Unknown"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, help="Path to NashvilleHousing.xlsx")
    parser.add_argument("--outdir", required=True, help="Output directory (e.g., data/clean)")
    args = parser.parse_args()

    os.makedirs(args.outdir, exist_ok=True)

    df_raw = pd.read_excel(args.input)
    df_raw.columns = [c.strip() for c in df_raw.columns] 
    df = df_raw.copy()

    # 1) Types / parsing
    df["SaleDate"] = pd.to_datetime(df["SaleDate"], errors="coerce")

    # 2) Fill missing PropertyAddress via ParcelID (if another row has the same ParcelID)
    mask_missing = df["PropertyAddress"].isna() | (df["PropertyAddress"].astype(str).str.strip() == "")
    if mask_missing.any():
        addr_map = (
            df.loc[~mask_missing, ["ParcelID", "PropertyAddress"]]
            .dropna()
            .drop_duplicates("ParcelID")
        )
        df = df.merge(addr_map, on="ParcelID", how="left", suffixes=("", "_filled"))
        df.loc[mask_missing, "PropertyAddress"] = df.loc[mask_missing, "PropertyAddress_filled"]
        df = df.drop(columns=["PropertyAddress_filled"])

    # 3) Normalize SoldAsVacant
    df["SoldAsVacant"] = df["SoldAsVacant"].apply(normalize_vacant)

    # 4) Split addresses into separate columns
    prop_split = df["PropertyAddress"].astype(str).str.split(",", n=1, expand=True)
    df["PropertyStreet"] = prop_split[0].str.strip().replace({"nan": np.nan})
    df["PropertyCity"] = prop_split[1].str.strip() if prop_split.shape[1] > 1 else np.nan
    df["PropertyCity"] = df["PropertyCity"].replace({"nan": np.nan})

    owner_split = df["OwnerAddress"].astype(str).str.split(",", n=2, expand=True)
    df["OwnerStreet"] = owner_split[0].str.strip().replace({"nan": np.nan})
    df["OwnerCity"] = owner_split[1].str.strip() if owner_split.shape[1] > 1 else np.nan
    df["OwnerState"] = owner_split[2].str.strip() if owner_split.shape[1] > 2 else np.nan
    df["OwnerCity"] = df["OwnerCity"].replace({"nan": np.nan})
    df["OwnerState"] = df["OwnerState"].replace({"nan": np.nan})

    # 5) Numeric columns
    numeric_cols = [
        "SalePrice", "Acreage", "LandValue", "BuildingValue", "TotalValue",
        "YearBuilt", "Bedrooms", "FullBath", "HalfBath",
    ]
    for col in numeric_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # 6) Quality filter (valid sales)
    df = df[df["SalePrice"].notna() & (df["SalePrice"] > 0) & df["SaleDate"].notna()].copy()

    # 7) De-duplication (common rule for this dataset)
    dedup_subset = ["ParcelID", "PropertyAddress", "SalePrice", "SaleDate", "LegalReference"]
    df = df.sort_values("UniqueID").drop_duplicates(subset=dedup_subset, keep="first")

    # 8) Derived fields for the date dimension
    df["SaleYear"] = df["SaleDate"].dt.year
    df["SaleMonth"] = df["SaleDate"].dt.month
    df["SaleQuarter"] = df["SaleDate"].dt.quarter
    df["SaleDay"] = df["SaleDate"].dt.day
    df["SaleDateKey"] = df["SaleDate"].dt.strftime("%Y%m%d").astype(int)

    # 9) Derived KPI: price per acre (useful for dashboards)
    df["PricePerAcre"] = df["SalePrice"] / df["Acreage"]

    # --- Fix dtypes: integer-like columns (avoid values like "1941.0") ---
    int_cols = ["YearBuilt", "Bedrooms", "FullBath", "HalfBath"]
    
    for c in int_cols:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce").round(0).astype("Int64")
    
    # (optional) also cast these columns to integers
    more_int_cols = ["LandValue", "BuildingValue", "TotalValue"]
    for c in more_int_cols:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce").round(0).astype("Int64")
    
    # (float measures)
    float_cols = ["Acreage", "SalePrice"]
    for c in float_cols:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    

    # 10) Export
    clean_csv = os.path.join(args.outdir, "nashville_clean.csv")
    df.to_csv(clean_csv, index=False)

    dim_date = (
        df[["SaleDate", "SaleDateKey", "SaleYear", "SaleQuarter", "SaleMonth", "SaleDay"]]
        .drop_duplicates()
        .sort_values("SaleDate")
    )
    dim_date["MonthName"] = dim_date["SaleDate"].dt.strftime("%B")
    dim_date["DayName"] = dim_date["SaleDate"].dt.strftime("%A")

    dim_date_csv = os.path.join(args.outdir, "dim_date.csv")
    dim_date.to_csv(dim_date_csv, index=False)

    print(f"[OK] Clean file: {clean_csv}")
    print(f"[OK] DimDate file: {dim_date_csv}")
    print(f"[INFO] Rows kept: {len(df):,} / {len(df_raw):,}")


if __name__ == "__main__":
    main()
