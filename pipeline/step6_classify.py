import os
import sys
from pathlib import Path

import numpy as np
import psycopg2
import rasterio
from dotenv import load_dotenv

# The rule: mangrove = a plant (NDVI > 0.3) that is wet and leafy (MVI > 1.5)
# and sits on low ground (8 m or less above sea level)
NDVI_MIN = 0.3
MVI_MIN = 1.5  # chosen by step6_tune.py on 2024; the same for every year
MAX_HEIGHT_M = 8  # 5 m removed real mangroves: the 30 m DEM has a few m of error

# 1. Which year? (e.g. python pipeline/step6_classify.py 2024)
if len(sys.argv) != 2:
    raise SystemExit("Usage: python pipeline/step6_classify.py YEAR")
year = int(sys.argv[1])

load_dotenv()
data_dir = os.getenv("MW_DATA_DIR")
if not data_dir:
    raise SystemExit("MW_DATA_DIR is not set in .env")
index_path = Path(data_dir) / "interim" / "index" / f"index_eastarm_{year}_v1.tif"
dea_path = Path(data_dir) / "raw" / "dea" / f"dea_mangroves_eastarm_{year}.tif"
dem_path = Path(data_dir) / "raw" / "dem" / "dem_eastarm.tif"
out_dir = Path(data_dir) / "interim" / "classified"
out_path = out_dir / f"mangrove_eastarm_{year}_v1.tif"

if not index_path.exists():
    raise SystemExit(f"No index file for {year}: run step 5 first")
if not dem_path.exists():
    raise SystemExit("No elevation file: run step1c_dem.py first")

# 2. Read NDVI, MVI and the ground height
with rasterio.open(index_path) as src:
    ndvi = src.read(1)
    mvi = src.read(2)
    profile = src.profile
with rasterio.open(dem_path) as src:
    height = src.read(1)  # metres above sea level

# 3. Apply the rule. Map values: 1 = mangrove, 0 = not, 255 = no data
looks_like_mangrove = (ndvi > NDVI_MIN) & (mvi > MVI_MIN)
low_ground = height <= MAX_HEIGHT_M
mangrove = looks_like_mangrove & low_ground
too_high = looks_like_mangrove & ~low_ground
print(f"Removed as too high (over {MAX_HEIGHT_M} m): {too_high.sum() * 0.01:,.0f} ha")
no_data = np.isnan(ndvi) | np.isnan(mvi)

result = np.zeros(ndvi.shape, dtype="uint8")  # start with all 0
result[mangrove] = 1
result[no_data] = 255

# 4. Save the map
profile.update(count=1, dtype="uint8", nodata=255)
out_dir.mkdir(parents=True, exist_ok=True)
tmp = out_path.with_suffix(".part")
with rasterio.open(tmp, "w", **profile) as dst:
    dst.write(result, 1)
    dst.set_band_description(1, "mangrove")
tmp.rename(out_path)
print("Saved", out_path.name)

# 5. Area: one pixel is 10 m x 10 m = 100 m2 = 0.01 hectares
print(f"Mangrove area: {mangrove.sum() * 0.01:,.0f} ha")

# 6. Compare with DEA Mangroves, on the black test squares only (as in step6_tune)
if not dea_path.exists():
    raise SystemExit(f"No DEA file for {year}: run step1b_dea.py to compare")

with rasterio.open(dea_path) as src:
    dea = src.read(1)
dea_mangrove = (dea >= 1) & (dea <= 3)

rows, cols = np.indices(ndvi.shape)
black = (rows // 100 + cols // 100) % 2 == 1
check = black & ~no_data

both = (mangrove & dea_mangrove & check).sum()
found = both / (dea_mangrove & check).sum()
right = both / (mangrove & check).sum()
f1 = 2 * found * right / (found + right)
print(f"DEA Mangroves area: {dea_mangrove.sum() * 0.01:,.0f} ha")
print(f"Against DEA (test squares): found {found:.0%}, right {right:.0%}")

# 7. Save the accuracy numbers to PostGIS (re-running replaces them)
conn = psycopg2.connect(
    host=os.getenv("PG_HOST"),
    port=os.getenv("PG_PORT"),
    dbname=os.getenv("PG_DB"),
    user=os.getenv("PG_USER"),
    password=os.getenv("PG_PASSWORD"),
)
cursor = conn.cursor()
sql = """
INSERT INTO results.accuracy (year, method, reference, found_pct, right_pct, f1)
VALUES (%s, %s, %s, %s, %s, %s)
ON CONFLICT (year, method, reference) DO UPDATE SET
    found_pct  = EXCLUDED.found_pct,
    right_pct  = EXCLUDED.right_pct,
    f1         = EXCLUDED.f1,
    checked_at = now()
"""
found_pct = round(float(found) * 100, 1)
right_pct = round(float(right) * 100, 1)
f1_score = round(float(f1), 3)
row = (year, "mvi_threshold", "DEA Mangroves", found_pct, right_pct, f1_score)
cursor.execute(sql, row)
conn.commit()
cursor.close()
conn.close()
print("Saved accuracy to results.accuracy")
