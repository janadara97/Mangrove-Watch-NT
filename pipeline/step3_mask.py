import os
import sys
from pathlib import Path

import numpy as np
import psycopg2
import rasterio
from dotenv import load_dotenv
from scipy.ndimage import binary_dilation

# 0. Settings: check everything before doing any work
if len(sys.argv) != 2:
    raise SystemExit("Usage: python pipeline/step3_mask.py YEAR")
year = int(sys.argv[1])

load_dotenv()
data_dir = os.getenv("MW_DATA_DIR")
if not data_dir:
    raise SystemExit("MW_DATA_DIR is not set in .env")
raw_dir = Path(data_dir) / "raw" / "s2" / str(year)
out_dir = Path(data_dir) / "interim" / "masked" / str(year)

# SCL classes to hide: no data, defective, cloud shadow, cloud (medium, high), cirrus
MASK_CLASSES = [0, 1, 3, 8, 9, 10]
BUFFER_PIXELS = 3  # grow the mask by 3 pixels (30 m): cloud edges are often missed

# 1. Ask PostGIS which days passed the quality check
conn = psycopg2.connect(
    host=os.getenv("PG_HOST"),
    port=os.getenv("PG_PORT"),
    dbname=os.getenv("PG_DB"),
    user=os.getenv("PG_USER"),
    password=os.getenv("PG_PASSWORD"),
)
cursor = conn.cursor()
cursor.execute(
    """
    SELECT file_name FROM ops.qa_result
    WHERE passed = TRUE
    AND
    extract(year FROM acquired) = %s
    ORDER BY acquired
    """,
    (year,),
)
names = [row[0] for row in cursor.fetchall()]
cursor.close()
conn.close()
print(len(names), "days passed the quality check for", year)
if not names:
    raise SystemExit(f"No passed days for {year}: run step 2 first")

# 2. Start with an empty output folder (interim files can always be rebuilt)
out_dir.mkdir(parents=True, exist_ok=True)
for old in out_dir.glob("*.tif"):
    old.unlink()

# 3. Hide cloud, shadow and no-data pixels in each day
for name in names:
    with rasterio.open(raw_dir / name) as src:
        bands = src.read([1, 2, 3, 4])  # green, red, nir, swir16
        scl = src.read(5)
        profile = src.profile

    hide = np.isin(scl, MASK_CLASSES)  # True = pixel to hide
    hide = binary_dilation(hide, iterations=BUFFER_PIXELS)  # add a 30 m margin
    bands[:, hide] = 0  # 0 = no data, in all four bands

    profile.update(count=4)
    out_path = out_dir / name.replace(".tif", "_masked.tif")
    tmp = out_path.with_suffix(".part")
    with rasterio.open(tmp, "w", **profile) as dst:
        dst.write(bands)
        dst.descriptions = ("green", "red", "nir", "swir16")
    tmp.rename(out_path)
    print(f"{out_path.name}: hid {hide.mean() * 100:.1f}% of pixels")

print("Saved", len(names), "masked days to", out_dir)
