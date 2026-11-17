import hashlib
import os
import shutil
import sys
from pathlib import Path

import geopandas as gpd
import psycopg2
from dotenv import load_dotenv

SOURCE = "Contains modified Copernicus Sentinel data"
LICENCE = "CC BY 4.0"

# 1. Which year? (e.g. python pipeline/step9_save.py 2024)
if len(sys.argv) != 2:
    raise SystemExit("Usage: python pipeline/step9_save.py YEAR")
year = int(sys.argv[1])
before_year = year - 1

load_dotenv()
data_dir = os.getenv("MW_DATA_DIR")
if not data_dir:
    raise SystemExit("MW_DATA_DIR is not set in .env")
interim = Path(data_dir) / "interim"
products_dir = Path(data_dir) / "products"
map_path = interim / "classified" / f"mangrove_eastarm_{year}_v1.tif"
polygons_path = interim / "polygons" / f"mangrove_eastarm_{year}_v1.gpkg"
change_path = interim / "change" / f"change_eastarm_{before_year}-{year}_v1.gpkg"

if not polygons_path.exists():
    raise SystemExit(f"No polygons for {year}: run step 7 first")

# 2. Connect to PostGIS
conn = psycopg2.connect(
    host=os.getenv("PG_HOST"),
    port=os.getenv("PG_PORT"),
    dbname=os.getenv("PG_DB"),
    user=os.getenv("PG_USER"),
    password=os.getenv("PG_PASSWORD"),
)
cursor = conn.cursor()

dataset_sql = """
INSERT INTO catalogue.dataset (file_name, product, year, sha256, source, licence, lineage)
VALUES (%s, %s, %s, %s, %s, %s, %s)
ON CONFLICT (file_name) DO UPDATE SET
    sha256   = EXCLUDED.sha256,
    lineage  = EXCLUDED.lineage,
    saved_at = now()
"""


# 3. Copy one file to products/, work out its checksum, record it in the catalogue
def save_file(path, product, lineage):
    new_path = products_dir / path.name
    shutil.copy(path, new_path)
    sha256 = hashlib.sha256(new_path.read_bytes()).hexdigest()  # file fingerprint
    row = (new_path.name, product, year, sha256, SOURCE, LICENCE, lineage)
    cursor.execute(dataset_sql, row)
    print("Saved", new_path.name, "sha256", sha256[:12] + "...")


products_dir.mkdir(parents=True, exist_ok=True)
save_file(
    map_path,
    "mangrove_map",
    f"Sentinel-2 L2A May-Oct {year}: cloud mask, median composite, "
    "mangrove = NDVI > 0.3 and MVI > 1.5 and height <= 8 m (SRTM DEM-S)",
)
save_file(
    polygons_path,
    "mangrove_polygons",
    f"{map_path.name} traced to polygons, patches under 0.1 ha dropped",
)

# 4. Mangrove polygons -> results.mangrove_extent (replace this year's rows)
patches = gpd.read_file(polygons_path)
cursor.execute("DELETE FROM results.mangrove_extent WHERE year = %s", (year,))
extent_sql = """
INSERT INTO results.mangrove_extent (year, area_ha, geom)
VALUES (%s, %s, ST_GeomFromText(%s, 7852))
"""
for polygon, area in zip(patches.geometry, patches["area_ha"]):
    cursor.execute(extent_sql, (year, area, polygon.wkt))  # wkt = shape as text
print("Saved", len(patches), "mangrove polygons to results.mangrove_extent")

# 5. Change polygons -> results.change_event (only if there is a year before)
if change_path.exists():
    save_file(
        change_path,
        "change_polygons",
        f"mangrove maps {before_year} and {year} compared pixel by pixel, "
        "patches under 0.1 ha dropped",
    )
    changes = gpd.read_file(change_path)
    kinds = changes["change"]  # "gain" or "loss"
    areas = changes["area_ha"]
    cursor.execute("DELETE FROM results.change_event WHERE to_year = %s", (year,))
    change_sql = """
    INSERT INTO results.change_event (from_year, to_year, change, area_ha, geom)
    VALUES (%s, %s, %s, %s, ST_GeomFromText(%s, 7852))
    """
    for polygon, kind, area in zip(changes.geometry, kinds, areas):
        cursor.execute(change_sql, (before_year, year, kind, area, polygon.wkt))
    print("Saved", len(changes), "change polygons to results.change_event")
else:
    print(f"No change file for {before_year} -> {year}: skipped (run step 8)")

# 6. Commit: everything above is saved together, or nothing is
conn.commit()
cursor.close()
conn.close()
print("Done:", year)
