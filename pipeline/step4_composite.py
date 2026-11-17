import os
import sys
import warnings
from pathlib import Path

import numpy as np
import rasterio
from dotenv import load_dotenv

# 0. Settings: check everything before doing any work
if len(sys.argv) != 2:
    raise SystemExit("Usage: python pipeline/step4_composite.py YEAR")
year = int(sys.argv[1])

load_dotenv()
data_dir = os.getenv("MW_DATA_DIR")
if not data_dir:
    raise SystemExit("MW_DATA_DIR is not set in .env")
masked_dir = Path(data_dir) / "interim" / "masked" / str(year)
out_dir = Path(data_dir) / "interim" / "composite"
out_path = out_dir / f"composite_eastarm_{year}_v1.tif"

BAND_NAMES = ["green", "red", "nir", "swir16"]

# 1. Find the masked days from step 3
files = sorted(masked_dir.glob("*_masked.tif"))
print("Found", len(files), "masked days for", year)
if not files:
    raise SystemExit(f"No masked days in {masked_dir}: run step 3 first")

with rasterio.open(files[0]) as src:
    profile = src.profile  # size, position and CRS to copy to the output

# 2. Median of each band over all days, one band at a time (saves memory)
medians = []
for band_number, band_name in enumerate(BAND_NAMES, start=1):
    layers = []
    for path in files:
        with rasterio.open(path) as src:
            layers.append(src.read(band_number))
    stack = np.stack(layers).astype("float32")  # shape: (days, rows, columns)
    stack[stack == 0] = np.nan  # hidden pixels must not count

    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)  # pixels never seen clear
        median = np.nanmedian(stack, axis=0)  # one value per pixel
    medians.append(median)
    print("Median done:", band_name)

# 3. How many clear days each pixel had (same for all bands, so use the last one)
clear_days = np.sum(~np.isnan(stack), axis=0)

# 4. Save the 4 median bands + the clear-day count as whole numbers (0 = no data)
result = np.stack([*medians, clear_days])
result = np.nan_to_num(result, nan=0).round().astype("uint16")

profile.update(count=5)
out_dir.mkdir(parents=True, exist_ok=True)
tmp = out_path.with_suffix(".part")
with rasterio.open(tmp, "w", **profile) as dst:
    dst.write(result)
    dst.descriptions = (*BAND_NAMES, "clear_days")
tmp.rename(out_path)

never_clear = (clear_days == 0).mean() * 100
print(f"Saved {out_path.name}")
print(f"Clear days per pixel: {clear_days.min()} to {clear_days.max()}")
print(f"Pixels never seen clear: {never_clear:.2f}%")
