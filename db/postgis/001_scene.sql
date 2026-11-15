CREATE EXTENSION IF NOT EXISTS postgis;
CREATE SCHEMA IF NOT EXISTS catalogue;

CREATE TABLE IF NOT EXISTS catalogue.scene (
    stac_id    text PRIMARY KEY,
    acquired   timestamptz,
    cloud_pct  real,
    geom       geometry(MultiPolygon, 7852)
);