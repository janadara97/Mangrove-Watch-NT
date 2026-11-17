import os
from pathlib import Path

import numpy as np
import rasterio
from dotenv import load_dotenv

# Finds the best MVI threshold, using DEA Mangroves 2024 as the answer sheet.
# Run it once, then copy the best number into step6_classify.py.
YEAR = 2024
MAX_HEIGHT_M = 8  # the same elevation limit as step6_classify.py

load_dotenv()
data_dir = os.getenv("MW_DATA_DIR")
if not data_dir:
    raise SystemExit("MW_DATA_DIR is not set in .env")
index_path = Path(data_dir) / "interim" / "index" / f"index_eastarm_{YEAR}_v1.tif"
dea_path = Path(data_dir) / "raw" / "dea" / f"dea_mangroves_eastarm_{YEAR}.tif"
dem_path = Path(data_dir) / "raw" / "dem" / "dem_eastarm.tif"

# 1. Read our two indexes, the DEA map and the ground height
with rasterio.open(index_path) as src:
    ndvi = src.read(1)
    mvi = src.read(2)
with rasterio.open(dea_path) as src:
    dea = src.read(1)
with rasterio.open(dem_path) as src:
    height = src.read(1)

dea_mangrove = (dea >= 1) & (dea <= 3)  # DEA classes 1, 2, 3 = mangrove
has_data = ~np.isnan(ndvi) & ~np.isnan(mvi)
low_ground = height <= MAX_HEIGHT_M

# 2. Checkerboard of 1 km squares (100 x 100 pixels)
#    white squares: used to choose the threshold
#    black squares: used only to test it (never mark your own exam)
rows, cols = np.indices(ndvi.shape)  # row and column number of every pixel
black = (rows // 100 + cols // 100) % 2 == 1
white = ~black


# 3. Mark a map against DEA, inside some squares only
def score(ours, squares):
    check = squares & has_data
    both = (ours & dea_mangrove & check).sum()  # pixels both maps call mangrove
    found = both / (dea_mangrove & check).sum()  # share of DEA mangroves we found
    right = both / (ours & check).sum()  # share of our mangroves DEA agrees with
    f1 = 2 * found * right / (found + right)  # high only if both are high
    return found, right, f1


# 4. Try each threshold on the white squares; keep the best
best_threshold = None
best_f1 = 0
for threshold in [1.0, 1.25, 1.5, 1.75, 2.0, 2.25, 2.5, 3.0, 3.5, 4.0, 4.5]:
    ours = (ndvi > 0.3) & (mvi > threshold) & low_ground
    found, right, f1 = score(ours, white)
    print(f"MVI > {threshold}: found {found:.0%}, right {right:.0%}, F1 {f1:.3f}")
    if f1 > best_f1:
        best_f1 = f1
        best_threshold = threshold

# 5. Test the winner on the black squares
ours = (ndvi > 0.3) & (mvi > best_threshold) & low_ground
found, right, f1 = score(ours, black)
print("Best threshold:", best_threshold)
print(f"On the test squares: found {found:.0%}, right {right:.0%}, F1 {f1:.3f}")
