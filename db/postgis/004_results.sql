-- Results of the pipeline: mangrove and change polygons, accuracy,
-- and a catalogue record for every finished file in products/.
CREATE SCHEMA IF NOT EXISTS results;

-- One row per finished file in products/ (saved by step 9)
CREATE TABLE IF NOT EXISTS catalogue.dataset (
    file_name  text PRIMARY KEY,
    product    text NOT NULL,
    year       integer NOT NULL,
    sha256     text NOT NULL,
    source     text NOT NULL,
    licence    text NOT NULL,
    lineage    text NOT NULL,
    saved_at   timestamptz NOT NULL DEFAULT now()
);

-- One row per mangrove patch per year (made by step 7, saved by step 9)
CREATE TABLE IF NOT EXISTS results.mangrove_extent (
    id       serial PRIMARY KEY,
    year     integer NOT NULL,
    area_ha  real NOT NULL,
    geom     geometry(Polygon, 7852) NOT NULL
);
CREATE INDEX IF NOT EXISTS mangrove_extent_geom_idx
    ON results.mangrove_extent USING GIST (geom);

-- One row per patch of gain or loss between two years (step 8, saved by step 9)
CREATE TABLE IF NOT EXISTS results.change_event (
    id         serial PRIMARY KEY,
    from_year  integer NOT NULL,
    to_year    integer NOT NULL,
    change     text NOT NULL CHECK (change IN ('gain', 'loss')),
    area_ha    real NOT NULL,
    geom       geometry(Polygon, 7852) NOT NULL
);
CREATE INDEX IF NOT EXISTS change_event_geom_idx
    ON results.change_event USING GIST (geom);

-- How well each year's map agrees with a reference map (saved by step 6)
CREATE TABLE IF NOT EXISTS results.accuracy (
    year        integer NOT NULL,
    method      text NOT NULL,
    reference   text NOT NULL,
    found_pct   real NOT NULL,  -- share of reference mangroves we found
    right_pct   real NOT NULL,  -- share of our mangroves the reference agrees with
    f1          real NOT NULL,  -- one score, high only when both are high
    checked_at  timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (year, method, reference)
);

-- Reporting views: read by the API, copied to SQL Server for Power BI
CREATE OR REPLACE VIEW results.v_area_by_year AS
SELECT year,
       count(*) AS patches,
       round(sum(area_ha)::numeric, 1) AS area_ha
FROM results.mangrove_extent
GROUP BY year;

CREATE OR REPLACE VIEW results.v_change_by_year AS
SELECT from_year,
       to_year,
       round(sum(CASE WHEN change = 'gain' THEN area_ha ELSE 0 END)::numeric, 1) AS gain_ha,
       round(sum(CASE WHEN change = 'loss' THEN area_ha ELSE 0 END)::numeric, 1) AS loss_ha,
       round(sum(CASE WHEN change = 'gain' THEN area_ha ELSE -area_ha END)::numeric, 1) AS net_ha
FROM results.change_event
GROUP BY from_year, to_year;
