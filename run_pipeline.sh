#!/usr/bin/env bash
set -euo pipefail

# End-to-end pipeline: cleaning -> DDL -> ETL -> dashboards
# (adapt the database settings and .env file to your environment)

PROJECT_ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$PROJECT_ROOT"

echo "[1/4] Pandas cleaning..."
python etl/01_clean_data.py --input data/raw/NashvilleHousing.xlsx --outdir data/clean

echo "[2/4] Creating PostgreSQL schema..."
psql -d "${PGDATABASE:-nashville_dwh}" -f sql/ddl_dwh.sql

echo "[3/4] Initial load (pygramETL)..."
python etl/02_load_dwh.py --csv data/clean/nashville_clean.csv --dim-date data/clean/dim_date.csv --mode initial

echo "[4/4] Matplotlib dashboards..."
python bi/03_dashboards.py --outdir reports/figures

echo "[OK] Pipeline finished."
