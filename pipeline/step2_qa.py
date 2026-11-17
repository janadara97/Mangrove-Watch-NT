import os
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import psycopg2
import rasterio
from dotenv import load_dotenv

# 1. Settings
if len(sys.argv) != 2:
    raise SystemExit("Usage: python pipeline/step2_qa.py YEAR")
year = int(sys.argv[1])

load_dotenv()
data_dir = os.getenv("MW_DATA_DIR")
if not data_dir:
    raise SystemExit("MW_DATA_DIR is not set in .env")
raw_dir = Path(data_dir) / "raw" / "s2" / str(year)

MAX_NODATA_PCT = 50  # fail a day if more than this % of the area has no data
MAX_CLOUD_LAND_PCT = 50  # fail a day if more than this % of the land is cloud or shadow
LAND_NIR = 500  # median NIR above this = land (reflectance 0.05)
CLOUD_CLASSES = [3, 8, 9, 10]  # SCL: shadow, cloud medium, cloud high, thin cirrus

# 2. Find the day files
files = sorted(raw_dir.glob("s2_eastarm_*.tif"))
print("Found", len(files), "files for", year)
if not files:
    raise SystemExit(f"No files in {raw_dir}: run step 1 for {year} first")

# 3. Read NIR (band 3) and SCL (band 5) from every file
nir_list = []
scl_list = []
for path in files:
    with rasterio.open(path) as src:
        nir_list.append(src.read(3))
        scl_list.append(src.read(5))

# 4. Land mask: the median NIR of all days, per pixel
nir = np.stack(nir_list).astype("float32")  # shape: (days, rows, columns)
nir[nir == 0] = np.nan  # 0 = no data: leave it out of the median
median_nir = np.nanmedian(nir, axis=0)  # one value per pixel
land = median_nir > LAND_NIR  # True = land, False = water
print(f"Land is {land.mean() * 100:.1f}% of the area")

# 5. Check each day
results = []
for path, scl in zip(files, scl_list):
    has_data = scl > 0
    nodata_pct = round(float((~has_data).mean() * 100), 1)

    cloud = np.isin(scl, CLOUD_CLASSES)
    land_seen = land & has_data
    if land_seen.any():
        cloud_land_pct = round(float(cloud[land_seen].mean() * 100), 1)
    else:
        cloud_land_pct = 100.0  # no land visible at all: treat as fully cloudy

    reasons = []
    if nodata_pct > MAX_NODATA_PCT:
        reasons.append(f"no data {nodata_pct:.0f}%")
    if cloud_land_pct > MAX_CLOUD_LAND_PCT:
        reasons.append(f"cloud over land {cloud_land_pct:.0f}%")
    passed = len(reasons) == 0
    reason = "; ".join(reasons) or None

    acquired = datetime.strptime(path.stem[-8:], "%Y%m%d").date()
    results.append((path.name, acquired, nodata_pct, cloud_land_pct, passed, reason))

    status = "PASS" if passed else "FAIL"
    print(path.name, nodata_pct, cloud_land_pct, status, reason or "")

# 6. Save to PostGIS (re-running replaces the old numbers)
conn = psycopg2.connect(
    host=os.getenv("PG_HOST"),
    port=os.getenv("PG_PORT"),
    dbname=os.getenv("PG_DB"),
    user=os.getenv("PG_USER"),
    password=os.getenv("PG_PASSWORD"),
)
cursor = conn.cursor()

sql = """
INSERT INTO ops.qa_result (file_name, acquired, nodata_pct, cloud_land_pct, passed, reason)
VALUES (%s, %s, %s, %s, %s, %s)
ON CONFLICT (file_name) DO UPDATE SET
    acquired       = EXCLUDED.acquired,
    nodata_pct     = EXCLUDED.nodata_pct,
    cloud_land_pct = EXCLUDED.cloud_land_pct,
    passed         = EXCLUDED.passed,
    reason         = EXCLUDED.reason,
    checked_at     = now()
"""
for row in results:
    cursor.execute(sql, row)

conn.commit()
cursor.close()
conn.close()

failed = [r[0] for r in results if not r[4]]
passed_count = len(results) - len(failed)
print(f"Saved {len(results)} results: {passed_count} passed, {len(failed)} failed")
