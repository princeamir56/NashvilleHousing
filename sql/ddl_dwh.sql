-- =========================================================
-- Nashville Housing - Data Warehouse (PostgreSQL)
-- Star schema (DWH schema) + audit table for incremental loads
-- =========================================================

-- 1) Schemas
CREATE SCHEMA IF NOT EXISTS staging;
CREATE SCHEMA IF NOT EXISTS dwh;

-- 2) Optional staging table (cleaned file landing)
DROP TABLE IF EXISTS staging.nashville_clean;
CREATE TABLE staging.nashville_clean (
    unique_id          BIGINT,
    parcel_id          TEXT,
    land_use           TEXT,
    propertyaddress    TEXT,
    saledate           TIMESTAMP,
    saleprice          NUMERIC,
    legalreference     TEXT,
    soldasvacant       TEXT,
    ownername          TEXT,
    owneraddress       TEXT,
    acreage            NUMERIC,
    taxdistrict        TEXT,
    landvalue          NUMERIC,
    buildingvalue      NUMERIC,
    totalvalue         NUMERIC,
    yearbuilt          INT,
    bedrooms           INT,
    fullbath           INT,
    halfbath           INT,
    propertystreet     TEXT,
    propertycity       TEXT,
    ownerstreet        TEXT,
    ownercity          TEXT,
    ownerstate         TEXT,
    saleyear           INT,
    salemonth          INT,
    salequarter        INT,
    saleday            INT,
    saledatekey        INT,
    priceperacre       NUMERIC
);

-- 3) Dimensions
DROP TABLE IF EXISTS dwh.dim_date CASCADE;
CREATE TABLE dwh.dim_date (
    date_key     INT PRIMARY KEY,            -- e.g. 20130102
    full_date    DATE NOT NULL,
    day          INT NOT NULL,
    month        INT NOT NULL,
    month_name   TEXT NOT NULL,
    quarter      INT NOT NULL,
    year         INT NOT NULL,
    day_name     TEXT NOT NULL
);

DROP TABLE IF EXISTS dwh.dim_property CASCADE;
CREATE TABLE dwh.dim_property (
    property_key  BIGSERIAL PRIMARY KEY,
    parcel_id     TEXT NOT NULL,
    land_use      TEXT,
    acreage       NUMERIC,
    year_built    INT,
    bedrooms      INT,
    full_bath     INT,
    half_bath     INT,
    -- Natural key uniqueness (ParcelID is generally stable in this dataset)
    CONSTRAINT uq_dim_property UNIQUE(parcel_id)
);

DROP TABLE IF EXISTS dwh.dim_location CASCADE;
CREATE TABLE dwh.dim_location (
    location_key     BIGSERIAL PRIMARY KEY,
    property_street  TEXT,
    property_city    TEXT,
    tax_district     TEXT,
    CONSTRAINT uq_dim_location UNIQUE(property_street, property_city, tax_district)
);

DROP TABLE IF EXISTS dwh.dim_owner CASCADE;
CREATE TABLE dwh.dim_owner (
    owner_key     BIGSERIAL PRIMARY KEY,
    owner_name    TEXT,
    owner_street  TEXT,
    owner_city    TEXT,
    owner_state   TEXT,
    CONSTRAINT uq_dim_owner UNIQUE(owner_name, owner_street, owner_city, owner_state)
);

DROP TABLE IF EXISTS dwh.dim_vacant CASCADE;
CREATE TABLE dwh.dim_vacant (
    vacant_key        BIGSERIAL PRIMARY KEY,
    sold_as_vacant    TEXT NOT NULL,
    CONSTRAINT uq_dim_vacant UNIQUE(sold_as_vacant)
);

-- 4) Fact table
DROP TABLE IF EXISTS dwh.fact_sales CASCADE;
CREATE TABLE dwh.fact_sales (
    sale_key        BIGSERIAL PRIMARY KEY,

    -- Source id for traceability and incremental load control
    unique_id       BIGINT UNIQUE,

    -- Foreign keys
    date_key        INT NOT NULL REFERENCES dwh.dim_date(date_key),
    property_key    BIGINT NOT NULL REFERENCES dwh.dim_property(property_key),
    location_key    BIGINT NOT NULL REFERENCES dwh.dim_location(location_key),
    owner_key       BIGINT NOT NULL REFERENCES dwh.dim_owner(owner_key),
    vacant_key      BIGINT NOT NULL REFERENCES dwh.dim_vacant(vacant_key),

    -- Degenerate dimension
    legal_reference TEXT,

    -- Measures
    sale_price      NUMERIC,
    land_value      NUMERIC,
    building_value  NUMERIC,
    total_value     NUMERIC,
    price_per_acre  NUMERIC,

    -- Audit columns
    load_ts         TIMESTAMP NOT NULL DEFAULT NOW()
);

-- Helpful indexes
CREATE INDEX IF NOT EXISTS idx_fact_sales_date_key ON dwh.fact_sales(date_key);
CREATE INDEX IF NOT EXISTS idx_fact_sales_property_key ON dwh.fact_sales(property_key);
CREATE INDEX IF NOT EXISTS idx_fact_sales_location_key ON dwh.fact_sales(location_key);
CREATE INDEX IF NOT EXISTS idx_fact_sales_owner_key ON dwh.fact_sales(owner_key);

-- 5) ETL audit for incremental runs (bonus "excellence")
DROP TABLE IF EXISTS dwh.etl_audit;
CREATE TABLE dwh.etl_audit (
    pipeline_name    TEXT PRIMARY KEY,
    last_unique_id   BIGINT NOT NULL DEFAULT 0,
    last_run_ts      TIMESTAMP NOT NULL DEFAULT NOW(),
    last_row_count   BIGINT NOT NULL DEFAULT 0,
    notes            TEXT
);

INSERT INTO dwh.etl_audit(pipeline_name, last_unique_id, last_row_count, notes)
VALUES ('nashville_sales', 0, 0, 'Initialized')
ON CONFLICT (pipeline_name) DO NOTHING;
