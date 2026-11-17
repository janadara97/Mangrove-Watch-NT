import os
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import rasterio
from dotenv import load_dotenv
from rasterio.features import shapes
from shapely.geometry import shape

MIN_HECTARES = 0.1  # drop change patches smaller than this: mostly edge flicker

# 1. Which year? Compares the year before with this year
#    (e.g. python pipeline/step8_change.py 2024 compares 2023 with 2024)
if len(sys.argv) != 2:
    raise SystemExit("Usage: python pipeline/step8_change.py YEAR")
year = int(sys.argv[1])
before_year = year - 1

load_dotenv()
data_dir = os.getenv("MW_DATA_DIR")
if not data_dir:
    raise SystemExit("MW_DATA_DIR is not set in .env")
map_dir = Path(data_dir) / "interim" / "classified"
before_path = map_dir / f"mangrove_eastarm_{before_year}_v1.tif"
after_path = map_dir / f"mangrove_eastarm_{year}_v1.tif"
out_dir = Path(data_dir) / "interim" / "change"
out_path = out_dir / f"change_eastarm_{before_year}-{year}_v1.gpkg"

if not before_path.exists() or not after_path.exists():
    raise SystemExit(f"Need mangrove maps for {before_year} and {year}: run step 6")

# 2. Read both maps (1 = mangrove, 0 = not, 255 = no data)
with rasterio.open(before_path) as src:
    before = src.read(1)
with rasterio.open(after_path) as src:
    after = src.read(1)
    transform = src.transform
    crs = src.crs

# 3. Compare pixel by pixel. Change map: 1 = gain, 2 = loss, 0 = no change
#    (pixels with no data in either year match neither rule, so stay 0)
change = np.zeros(after.shape, dtype="uint8")
change[(before == 0) & (after == 1)] = 1  # gain: not mangrove -> mangrove
change[(before == 1) & (after == 0)] = 2  # loss: mangrove -> not mangrove

# 4. Trace the outline of each patch of gain or loss
polygons = []
kinds = []
for geometry, value in shapes(change, mask=change > 0, transform=transform):
    polygons.append(shape(geometry))
    if value == 1:
        kinds.append("gain")
    else:
        kinds.append("loss")

# 5. A table with one row per patch, and its area in hectares
patches = gpd.GeoDataFrame({"change": kinds}, geometry=polygons, crs=crs)
patches["area_ha"] = patches.area / 10000
patches["from_year"] = before_year
patches["to_year"] = year

# 6. Drop the tiny patches (mostly pixels flickering along mangrove edges)
found = len(patches)
patches = patches[patches["area_ha"] >= MIN_HECTARES]

# 7. Save as a GeoPackage
out_dir.mkdir(parents=True, exist_ok=True)
out_path.unlink(missing_ok=True)
patches.to_file(out_path, driver="GPKG")

# 8. Summary
gain = patches[patches["change"] == "gain"]["area_ha"].sum()
loss = patches[patches["change"] == "loss"]["area_ha"].sum()
print("Saved", out_path.name)
print(f"Patches: found {found}, kept {len(patches)} of at least {MIN_HECTARES} ha")
print(f"{before_year} -> {year}: gain {gain:,.1f} ha, loss {loss:,.1f} ha")
print(f"Net change: {gain - loss:+,.1f} ha")
