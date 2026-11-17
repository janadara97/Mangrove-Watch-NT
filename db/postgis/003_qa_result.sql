CREATE SCHEMA IF NOT EXISTS ops;

CREATE TABLE IF NOT EXISTS ops.qa_result (
    file_name       text PRIMARY KEY,
    acquired        date NOT NULL,
    nodata_pct      real NOT NULL,
    cloud_land_pct  real NOT NULL,
    passed          boolean NOT NULL,
    reason          text,
    checked_at      timestamptz NOT NULL DEFAULT now()
);
