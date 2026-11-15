CREATE INDEX IF NOT EXISTS scene_geom_idx
ON catalogue.scene
USING GIST (geom);