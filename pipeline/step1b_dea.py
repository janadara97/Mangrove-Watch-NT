import json
import os
import sys
from pathlib import Path

import odc.stac
import rioxarray  # noqa: F401  (adds the .rio save tools to xarray)
from dotenv import load_dotenv
from pystac_client import Client
from shapely.geometry import shape

# Downloads DEA Mangroves (Geoscience Australia, CC BY 4.0) for one year.
# It is Australia's official mangrove map (Landsat, 25 m). Step 6 uses it as
# the "answer sheet" to choose and check our MVI threshold.

# 1. Which year? (e.g. python pipeline/step1b_dea.py 2024)
if len(sys.argv) != 2:
    raise SystemExit("Usage: python pipeline/step1b_dea.py YEAR")
year = int(sys.argv[1])

load_dotenv()
data_dir = os.getenv("MW_DATA_DIR")
if not data_dir:
    raise SystemExit("MW_DATA_DIR is not set in .env")
out_dir = Path(data_dir) / "raw" / "dea"
out_path = out_dir / f"dea_mangroves_eastarm_{year}.tif"

# 2. Read the area (the same file as step 1)
project_dir = Path(__file__).resolve().parent.parent
aoi_path = project_dir / "data" / "aoi" / "darwin_harbour.geojson"
with open(aoi_path) as f:
    aoi = json.load(f)
area = aoi["features"][0]["geometry"]
bbox = shape(area).bounds  # west, south, east, north

# 3. Find the DEA Mangroves map for that year
catalog = Client.open("https://explorer.dea.ga.gov.au/stac")
search = catalog.search(
    collections=["ga_ls_mangrove_cover_cyear_3"],
    bbox=bbox,
    datetime=str(year),
    method="GET",  # this catalogue only accepts GET searches
)
items = list(search.items())
print("Found", len(items), "DEA Mangroves map for", year)
if not items:
    raise SystemExit(f"DEA Mangroves has no map for {year}")

# 4. Load it onto our 10 m grid (same settings as step 1, so pixels line up)
odc.stac.configure_rio(cloud_defaults=True, aws={"aws_unsigned": True})
ds = odc.stac.load(
    items,
    bands=["canopy_cover_class"],
    crs="EPSG:7852",
    resolution=10,
    bbox=bbox,
    resampling="nearest",  # class codes: never blend
)
dea = ds["canopy_cover_class"].isel(time=0)

# 5. Save. Values: 1 woodland, 2 open forest, 3 closed forest, 255 not mangrove
out_dir.mkdir(parents=True, exist_ok=True)
tmp = out_path.with_suffix(".part")
dea.rio.to_raster(tmp, driver="GTiff", compress="deflate")
tmp.rename(out_path)
print("Saved", out_path.name)
