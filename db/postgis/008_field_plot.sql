-- Field points from ODK Collect, copied from KoboToolbox by field/kobo_sync.py
CREATE SCHEMA IF NOT EXISTS field;

CREATE TABLE IF NOT EXISTS field.field_plot (
    kobo_id       bigint PRIMARY KEY,   -- Kobo's number for the answer (_id), stops duplicates
    visit_date    date NOT NULL,
    observer      text NOT NULL,
    is_mangrove   boolean NOT NULL,     -- the answer to "Is this spot mangrove?"
    photo_file    text,                 -- file name in /data/field/photos (empty if no photo)
    notes         text,
    submitted_at  timestamptz NOT NULL, -- when the phone sent it
    synced_at     timestamptz NOT NULL DEFAULT now(),
    geom          geometry(Point, 7852) NOT NULL
);
CREATE INDEX IF NOT EXISTS field_plot_geom_idx
    ON field.field_plot USING GIST (geom);
