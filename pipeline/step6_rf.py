import os
import sys
from pathlib import Path

import numpy as np
import rasterio
from dotenv import load_dotenv
from sklearn.ensemble import RandomForestClassifier

# Random forest: a comparison for the MVI threshold in step6_classify.py.
# It learns "mangrove or not" from DEA Mangroves on the white squares
# and is tested on the black squares, exactly like the threshold.
MVI_MIN = 1.5  # the threshold from step 6, to compare against
MAX_HEIGHT_M = 8  # the same elevation limit as step 6, used on both maps
SAMPLES = 20000  # how many example pixels the forest learns from

# 1. Which year? (e.g. python pipeline/step6_rf.py 2024)
if len(sys.argv) != 2:
    raise SystemExit("Usage: python pipeline/step6_rf.py YEAR")
year = int(sys.argv[1])

load_dotenv()
data_dir = os.getenv("MW_DATA_DIR")
if not data_dir:
    raise SystemExit("MW_DATA_DIR is not set in .env")
interim = Path(data_dir) / "interim"
composite_path = interim / "composite" / f"composite_eastarm_{year}_v1.tif"
index_path = interim / "index" / f"index_eastarm_{year}_v1.tif"
dea_path = Path(data_dir) / "raw" / "dea" / f"dea_mangroves_eastarm_{year}.tif"
out_path = interim / "classified" / f"mangrove-rf_eastarm_{year}_v1.tif"

if not index_path.exists() or not dea_path.exists():
    raise SystemExit(f"Run step 5 and step1b_dea.py for {year} first")

# 2. Read the features (what the forest looks at) and the labels (the answers)
with rasterio.open(composite_path) as src:
    green = src.read(1).astype("float32")
    red = src.read(2).astype("float32")
    nir = src.read(3).astype("float32")
    swir = src.read(4).astype("float32")
with rasterio.open(index_path) as src:
    ndvi = src.read(1)
    mvi = src.read(2)
    profile = src.profile
with rasterio.open(dea_path) as src:
    dea = src.read(1)
with rasterio.open(Path(data_dir) / "raw" / "dem" / "dem_eastarm.tif") as src:
    height = src.read(1)

dea_mangrove = (dea >= 1) & (dea <= 3)  # the answers: True = mangrove
has_data = ~np.isnan(ndvi) & ~np.isnan(mvi)
low_ground = height <= MAX_HEIGHT_M

# 3. Put the 6 features side by side: shape (rows, columns, 6)
names = ["green", "red", "nir", "swir", "ndvi", "mvi"]
features = np.stack([green, red, nir, swir, ndvi, mvi], axis=-1)

# 4. Checkerboard of 1 km squares (same as step6_tune.py)
rows, cols = np.indices(ndvi.shape)
black = (rows // 100 + cols // 100) % 2 == 1
white = ~black

# 5. Training table from the white squares: one row per pixel, one column per feature
table = features[white & has_data]  # shape (pixels, 6)
answers = dea_mangrove[white & has_data]  # shape (pixels,)
rng = np.random.default_rng(0)  # fixed seed: the same random pick every run
pick = rng.choice(len(table), SAMPLES, replace=False)

# 6. Train: 100 trees, each learns from a random part of the examples
model = RandomForestClassifier(n_estimators=100, random_state=0, n_jobs=-1)
model.fit(table[pick], answers[pick])
print("Trained on", SAMPLES, "pixels")

# 7. Ask the forest about every pixel that has data (the trees vote)
rf_mangrove = np.zeros(ndvi.shape, dtype=bool)
rf_mangrove[has_data] = model.predict(features[has_data])
rf_mangrove = rf_mangrove & low_ground  # same elevation limit as the threshold

# 8. Mark both maps against DEA on the black squares
threshold_mangrove = (ndvi > 0.3) & (mvi > MVI_MIN) & low_ground
check = black & has_data


def score(ours):
    both = (ours & dea_mangrove & check).sum()
    found = both / (dea_mangrove & check).sum()
    right = both / (ours & check).sum()
    f1 = 2 * found * right / (found + right)
    return f"found {found:.0%}, right {right:.0%}, F1 {f1:.3f}"


print("MVI threshold: ", score(threshold_mangrove))
print("Random forest: ", score(rf_mangrove))

# 9. Which features did the forest rely on most?
for name, importance in zip(names, model.feature_importances_):
    print(f"  {name}: {importance:.0%}")

# 10. Save the forest's map: 1 = mangrove, 0 = not, 255 = no data
result = np.zeros(ndvi.shape, dtype="uint8")
result[rf_mangrove] = 1
result[~has_data] = 255

profile.update(count=1, dtype="uint8", nodata=255)
tmp = out_path.with_suffix(".part")
with rasterio.open(tmp, "w", **profile) as dst:
    dst.write(result, 1)
    dst.set_band_description(1, "mangrove_rf")
tmp.rename(out_path)
print("Saved", out_path.name)
print(f"Mangrove area: {rf_mangrove.sum() * 0.01:,.0f} ha")
