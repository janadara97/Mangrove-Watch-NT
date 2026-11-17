import os
import sys
from pathlib import Path

import numpy as np
import rasterio
from dotenv import load_dotenv

# 1. Which year? (e.g. python pipeline/step5_index.py 2024)
if len(sys.argv) != 2:
    raise SystemExit("Usage: python pipeline/step5_index.py YEAR")
year = int(sys.argv[1])

# 2. Where the input and output files are
load_dotenv()
data_dir = os.getenv("MW_DATA_DIR")
if not data_dir:
    raise SystemExit("MW_DATA_DIR is not set in .env")
in_dir = Path(data_dir) / "interim" / "composite"
out_dir = Path(data_dir) / "interim" / "index"
in_path = in_dir / f"composite_eastarm_{year}_v1.tif"
out_path = out_dir / f"index_eastarm_{year}_v1.tif"

if not in_path.exists():
    raise SystemExit(f"No composite for {year}: run step 4 first")

# 3. Read each band, as decimals (whole numbers can't go below 0)
with rasterio.open(in_path) as src:
    green = src.read(1).astype("float32")
    red = src.read(2).astype("float32")
    nir = src.read(3).astype("float32")
    swir = src.read(4).astype("float32")
    profile = src.profile

# 4. NDVI = (NIR - Red) / (NIR + Red): is it a plant?
bottom = nir + red
bottom[bottom == 0] = np.nan  # can't divide by 0: mark as missing
ndvi = (nir - red) / bottom

# 5. MVI = (NIR - Green) / (SWIR - Green): is it a mangrove?
bottom = swir - green
bottom[bottom == 0] = np.nan  # can't divide by 0: mark as missing
mvi = (nir - green) / bottom

# 6. Save NDVI as band 1 and MVI as band 2
profile.update(count=2, dtype="float32", nodata=np.nan)
out_dir.mkdir(parents=True, exist_ok=True)
tmp = out_path.with_suffix(".part")
with rasterio.open(tmp, "w", **profile) as dst:
    dst.write(ndvi, 1)
    dst.write(mvi, 2)
    dst.set_band_description(1, "ndvi")
    dst.set_band_description(2, "mvi")
tmp.rename(out_path)

# 7. Print a short check
plants = ndvi > 0.3
print("Saved", out_path.name)
print("Plants (NDVI > 0.3):", round(plants.mean() * 100, 1), "% of the area")
print("Typical MVI of plants:", round(float(np.nanmedian(mvi[plants])), 1))
