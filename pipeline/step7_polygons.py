import os
import sys
from pathlib import Path

import geopandas as gpd
import rasterio
from dotenv import load_dotenv
from rasterio.features import shapes
from shapely.geometry import shape

MIN_HECTARES = 0.1  # drop patches smaller than this (10 pixels): mostly noise

# 1. Which year? (e.g. python pipeline/step7_polygons.py 2024)
if len(sys.argv) != 2:
    raise SystemExit("Usage: python pipeline/step7_polygons.py YEAR")
year = int(sys.argv[1])

load_dotenv()
data_dir = os.getenv("MW_DATA_DIR")
if not data_dir:
    raise SystemExit("MW_DATA_DIR is not set in .env")
in_path = Path(data_dir) / "interim" / "classified" / f"mangrove_eastarm_{year}_v1.tif"
out_dir = Path(data_dir) / "interim" / "polygons"
out_path = out_dir / f"mangrove_eastarm_{year}_v1.gpkg"

if not in_path.exists():
    raise SystemExit(f"No mangrove map for {year}: run step 6 first")

# 2. Read the mangrove map (1 = mangrove, 0 = not, 255 = no data)
with rasterio.open(in_path) as src:
    result = src.read(1)
    transform = src.transform  # turns pixel row/column into map coordinates
    crs = src.crs

# 3. Trace the outline of each group of touching mangrove pixels
polygons = []
for geometry, value in shapes(result, mask=result == 1, transform=transform):
    polygons.append(shape(geometry))  # outline -> shapely polygon

# 4. A table with one row per patch, and its area (EPSG:7852 is in metres)
patches = gpd.GeoDataFrame(geometry=polygons, crs=crs)
patches["area_ha"] = patches.area / 10000  # 10,000 m2 = 1 hectare
patches["year"] = year

# 5. Drop the tiny patches
found = len(patches)
patches = patches[patches["area_ha"] >= MIN_HECTARES]

# 6. Save as a GeoPackage (one file, opens in QGIS)
out_dir.mkdir(parents=True, exist_ok=True)
out_path.unlink(missing_ok=True)  # replace the old file if there is one
patches.to_file(out_path, driver="GPKG")

print("Saved", out_path.name)
print(f"Patches: found {found}, kept {len(patches)} of at least {MIN_HECTARES} ha")
print(f"Mangrove area: {patches['area_ha'].sum():,.0f} ha")
print(f"Biggest patch: {patches['area_ha'].max():,.0f} ha")
