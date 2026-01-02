"""
03_dashboards.py
Generate Matplotlib dashboards from the PostgreSQL Data Warehouse.

Outputs:
- KPI export (CSV)
- PNG figures saved under reports/figures
"""

from __future__ import annotations
import argparse
import os

import pandas as pd
import matplotlib.pyplot as plt
from dotenv import load_dotenv
from sqlalchemy import create_engine, text


def make_engine():
    load_dotenv()
    host = os.getenv("PGHOST", "localhost")
    port = os.getenv("PGPORT", "5432")
    db = os.getenv("PGDATABASE", "nashville_dwh")
    user = os.getenv("PGUSER", "postgres")
    pw = os.getenv("PGPASSWORD", "prince")
    url = f"postgresql+psycopg2://{user}:{pw}@{host}:{port}/{db}"
    return create_engine(url)


def savefig(path: str) -> None:
    plt.tight_layout()
    plt.savefig(path, dpi=160)
    plt.close()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--outdir", default="reports/figures", help="Output directory for PNG figures")
    args = parser.parse_args()
    os.makedirs(args.outdir, exist_ok=True)

    engine = make_engine()

    # Global KPIs
    kpi = pd.read_sql(
        text("""
        SELECT
            COUNT(*) AS total_sales,
            AVG(sale_price) AS avg_price,
            PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY sale_price) AS median_price
        FROM dwh.fact_sales
        """),
        engine,
    )
    kpi.to_csv(os.path.join(args.outdir, "kpi_global.csv"), index=False)

    # Average price per month
    ts = pd.read_sql(
        text("""
        SELECT
            DATE_TRUNC('month', d.full_date)::date AS month,
            AVG(f.sale_price) AS avg_price,
            COUNT(*) AS total_sales
        FROM dwh.fact_sales f
        JOIN dwh.dim_date d ON d.date_key = f.date_key
        GROUP BY 1
        ORDER BY 1
        """),
        engine,
    )
    plt.figure(figsize=(10, 4))
    plt.plot(ts["month"], ts["avg_price"])
    plt.title("Average Sale Price by Month (Nashville)")
    plt.xlabel("Month")
    plt.ylabel("Average sale price")
    savefig(os.path.join(args.outdir, "avg_price_by_month.png"))

    # Top LandUse by average price
    landuse = pd.read_sql(
        text("""
        SELECT
            p.land_use,
            AVG(f.sale_price) AS avg_price,
            COUNT(*) AS total_sales
        FROM dwh.fact_sales f
        JOIN dwh.dim_property p ON p.property_key = f.property_key
        GROUP BY 1
        HAVING p.land_use IS NOT NULL
        ORDER BY avg_price DESC
        LIMIT 10
        """),
        engine,
    )
    plt.figure(figsize=(10, 5))
    plt.barh(landuse["land_use"][::-1], landuse["avg_price"][::-1])
    plt.title("Top 10 Land Use Categories by Average Price")
    plt.xlabel("Average sale price")
    plt.ylabel("Land use")
    savefig(os.path.join(args.outdir, "top_landuse_by_avg_price.png"))

    # Top cities by average price
    cities = pd.read_sql(
        text("""
        SELECT
            l.property_city AS city,
            AVG(f.sale_price) AS avg_price,
            COUNT(*) AS total_sales
        FROM dwh.fact_sales f
        JOIN dwh.dim_location l ON l.location_key = f.location_key
        GROUP BY 1
        HAVING l.property_city IS NOT NULL
        ORDER BY avg_price DESC
        LIMIT 10
        """),
        engine,
    )
    plt.figure(figsize=(10, 5))
    plt.barh(cities["city"][::-1], cities["avg_price"][::-1])
    plt.title("Top 10 Cities by Average Price")
    plt.xlabel("Average sale price")
    plt.ylabel("City")
    savefig(os.path.join(args.outdir, "top_cities_by_avg_price.png"))

    # SalePrice distribution
    prices = pd.read_sql(text("SELECT sale_price FROM dwh.fact_sales WHERE sale_price IS NOT NULL"), engine)
    plt.figure(figsize=(8, 4))
    plt.hist(prices["sale_price"], bins=50)
    plt.title("Sale Price Distribution")
    plt.xlabel("Sale price")
    plt.ylabel("Number of sales")
    savefig(os.path.join(args.outdir, "hist_saleprice.png"))

    # SalePrice vs Bedrooms (sample)
    scatter = pd.read_sql(
        text("""
        SELECT f.sale_price, p.bedrooms
        FROM dwh.fact_sales f
        JOIN dwh.dim_property p ON p.property_key = f.property_key
        WHERE f.sale_price IS NOT NULL AND p.bedrooms IS NOT NULL
        LIMIT 20000
        """),
        engine,
    )
    plt.figure(figsize=(7, 5))
    plt.scatter(scatter["bedrooms"], scatter["sale_price"], s=6, alpha=0.3)
    plt.title("Sale Price vs Bedrooms (sample)")
    plt.xlabel("Bedrooms")
    plt.ylabel("SalePrice")
    savefig(os.path.join(args.outdir, "scatter_price_bedrooms.png"))
    
    # Yearly trend: average vs median sale price
    annual = pd.read_sql(
        text("""
        SELECT
            d.year AS year,
            AVG(f.sale_price) AS avg_price,
            PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY f.sale_price) AS median_price
        FROM dwh.fact_sales f
        JOIN dwh.dim_date d ON d.date_key = f.date_key
        WHERE f.sale_price IS NOT NULL
        GROUP BY d.year
        ORDER BY d.year
        """),
        engine,
    )
    annual["avg_price"] = annual["avg_price"].astype(float)
    annual["median_price"] = annual["median_price"].astype(float)
    plt.figure(figsize=(10, 5))
    plt.plot(annual["year"], annual["avg_price"], marker="o", label="Average")
    plt.plot(annual["year"], annual["median_price"], marker="o", label="Median")
    plt.title("Yearly Sale Price Trend (Average vs Median)")
    plt.xlabel("Year")
    plt.ylabel("SalePrice")
    plt.grid(True, alpha=0.3)
    plt.legend()
    savefig(os.path.join(args.outdir, "yearly_price_trend_avg_vs_median.png"))
    
    # SalePrice distribution (<= 1,000,000) to reduce the effect of outliers
    prices_1m = pd.read_sql(
        text("""
        SELECT sale_price
        FROM dwh.fact_sales
        WHERE sale_price IS NOT NULL
          AND sale_price <= 1000000
        """),
        engine,
    )
    plt.figure(figsize=(10, 4.8))
    plt.hist(prices_1m["sale_price"], bins=40)
    plt.title("Sale Price Distribution (<= 1,000,000)")
    plt.xlabel("SalePrice")
    plt.ylabel("Number of sales")
    savefig(os.path.join(args.outdir, "hist_saleprice_le_1M.png"))


    # Acreage vs SalePrice (Acreage <= 10, sample of 3,000)
    acreage_scatter = pd.read_sql(
        text("""
        SELECT
            f.sale_price,
            p.acreage
        FROM dwh.fact_sales f
        JOIN dwh.dim_property p ON p.property_key = f.property_key
        WHERE f.sale_price IS NOT NULL
          AND p.acreage IS NOT NULL
          AND p.acreage <= 10
        ORDER BY RANDOM()
        LIMIT 3000
        """),
        engine,
    )
    acreage_scatter["sale_price"] = acreage_scatter["sale_price"].astype(float)
    acreage_scatter["acreage"] = acreage_scatter["acreage"].astype(float)
    plt.figure(figsize=(10, 4.8))
    plt.scatter(acreage_scatter["acreage"], acreage_scatter["sale_price"], s=16, alpha=0.35)
    plt.title("Acreage vs Sale Price (Acreage <= 10, sample of 3,000)")
    plt.xlabel("Acreage")
    plt.ylabel("SalePrice")
    plt.grid(True, alpha=0.25)
    savefig(os.path.join(args.outdir, "scatter_price_acreage_le_10_sample3000.png"))


    print(f"[OK] Figures generated in: {args.outdir}")
    print(f"[OK] KPI exported: {os.path.join(args.outdir, 'kpi_global.csv')}")


if __name__ == "__main__":
    main()
