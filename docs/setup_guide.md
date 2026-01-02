# Setup & Run Guide (PostgreSQL + Python)

This guide walks you through running the full project locally: creating the PostgreSQL schema, cleaning the dataset, loading the Data Warehouse with **pygramETL**, and generating the **Matplotlib** dashboards.

## 1) Unzip and open the project

From the project root you should see:

- `etl/` (cleaning + ETL)
- `sql/` (DDL + BI SQL queries)
- `bi/` (dashboards)
- `data/` (raw data)

## 2) Create a Python environment and install dependencies

### Linux / macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Windows (PowerShell)

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Quick check:

```bash
python --version
```

## 3) Install and start PostgreSQL

Make sure PostgreSQL is installed and running.

- **Windows:** Services → PostgreSQL → Start
- **Linux:** `sudo service postgresql start` (or `systemctl start postgresql`)
- **macOS:** Postgres.app or `brew services start postgresql`

Verify you can connect:

```bash
psql --version
psql -U postgres
```

## 4) Create a database (and optionally a dedicated user)

### Option A (simple): use the `postgres` user

```sql
CREATE DATABASE nashville_dwh;
```

### Option B (recommended): create a dedicated user

```sql
CREATE USER dwh_user WITH PASSWORD 'dwh_password';
CREATE DATABASE nashville_dwh OWNER dwh_user;
GRANT ALL PRIVILEGES ON DATABASE nashville_dwh TO dwh_user;
```

## 5) Create the Data Warehouse schema (DDL)

From the project root:

```bash
psql -U dwh_user -d nashville_dwh -f sql/ddl_dwh.sql
```

Quick verification (inside `psql`):

```sql
\dt dwh.*
```

You should see: `dim_date`, `dim_property`, `dim_location`, `dim_owner`, `dim_vacant`, `fact_sales`, `etl_audit`.

## 6) Configure the connection (.env)

Scripts read these environment variables:

- `PGHOST`, `PGPORT`, `PGDATABASE`, `PGUSER`, `PGPASSWORD`

Recommended method: create a `.env` file at the project root (same level as `etl/` and `sql/`).

Example:

```env
PGHOST=localhost
PGPORT=5432
PGDATABASE=nashville_dwh
PGUSER=dwh_user
PGPASSWORD=dwh_password
```

(Optional) connection test:

```bash
psql -h localhost -U dwh_user -d nashville_dwh
```

## 7) Run Pandas cleaning (generates clean CSV files)

```bash
python etl/01_clean_data.py --input data/raw/NashvilleHousing.xlsx --outdir data/clean
```

Expected outputs:

- `data/clean/nashville_clean.csv`
- `data/clean/dim_date.csv`

## 8) Load the Data Warehouse (pygramETL)

### Initial load (first run)

```bash
python etl/02_load_dwh.py --csv data/clean/nashville_clean.csv --dim-date data/clean/dim_date.csv --mode initial
```

Quick checks (inside `psql`):

```sql
SELECT COUNT(*) FROM dwh.fact_sales;
SELECT COUNT(*) FROM dwh.dim_property;
SELECT COUNT(*) FROM dwh.dim_location;
SELECT COUNT(*) FROM dwh.dim_owner;
SELECT COUNT(*) FROM dwh.dim_date;
```

### Incremental load (bonus)

The incremental mode loads only rows where `UniqueID > last_unique_id` stored in `dwh.etl_audit`.

```bash
python etl/02_load_dwh.py --csv data/clean/nashville_clean.csv --dim-date data/clean/dim_date.csv --mode incremental
```

Audit check:

```sql
SELECT * FROM dwh.etl_audit WHERE pipeline_name = 'nashville_sales';
```

## 9) Generate Matplotlib dashboards

```bash
python bi/03_dashboards.py --outdir reports/figures
```

Outputs:

- PNG files in `reports/figures/`
- `reports/figures/kpi_global.csv`

## 10) Run additional BI SQL queries

A ready-to-use file is provided:

```bash
psql -U dwh_user -d nashville_dwh -f sql/bi_queries.sql
```

## Troubleshooting

### `psycopg2.OperationalError: connection refused`

- PostgreSQL is not started, or `PGHOST/PGPORT` are incorrect.
- Typical local values: `PGHOST=localhost`, `PGPORT=5432`.

### `password authentication failed`

- Wrong user/password in `.env`.
- Test:

```bash
psql -h localhost -U dwh_user -d nashville_dwh
```

### `permission denied for schema dwh`

If the database was created by `postgres` and you run scripts as another user:

```sql
GRANT ALL ON SCHEMA dwh TO dwh_user;
GRANT ALL ON SCHEMA staging TO dwh_user;
```
