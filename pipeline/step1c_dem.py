import json
import os
from pathlib import Path

import odc.stac
import rioxarray  # noqa: F401  (adds the .rio save tools to xarray)
from dotenv import load_dotenv
from pystac_client import Client
from shapely.geometry import shape

# Downloads the elevation model (DEM) for the area. Run once: it has no year.
# SRTM 1 Second DEM-S (Geoscience Australia, CC BY 4.0): ground height in metres
# above sea level, 30 m pixels, with most of the tree height removed.
# Step 6 uses it so mangroves can't be mapped on high ground.

load_dotenv()
data_dir = os.getenv("MW_DATA_DIR")
if not data_dir:
    raise SystemExit("MW_DATA_DIR is not set in .env")
out_dir = Path(data_dir) / "raw" / "dem"
out_path = out_dir / "dem_eastarm.tif"

# 1. Read the area (the same file as step 1)
project_dir = Path(__file__).resolve().parent.parent
aoi_path = project_dir / "data" / "aoi" / "darwin_harbour.geojson"
with open(aoi_path) as f:
    aoi = json.load(f)
bbox = shape(aoi["features"][0]["geometry"]).bounds

# 2. Find the DEM
catalog = Client.open("https://explorer.dea.ga.gov.au/stac")
search = catalog.search(collections=["ga_srtm_dem1sv1_0"], bbox=bbox, method="GET")
items = list(search.items())
print("Found", len(items), "DEM tile(s)")
if not items:
    raise SystemExit("No DEM found for the area")

# 3. Load it onto our 10 m grid (same settings as step 1, so pixels line up)
odc.stac.configure_rio(cloud_defaults=True, aws={"aws_unsigned": True})
ds = odc.stac.load(
    items,
    bands=["dem_s"],
    crs="EPSG:7852",
    resolution=10,
    bbox=bbox,
    resampling="bilinear",  # heights are smooth numbers, so blending is fine
)
dem = ds["dem_s"].isel(time=0)

# 4. Save
out_dir.mkdir(parents=True, exist_ok=True)
tmp = out_path.with_suffix(".part")
dem.rio.to_raster(tmp, driver="GTiff", compress="deflate")
tmp.rename(out_path)
print("Saved", out_path.name)
print(f"Height from {float(dem.min()):.1f} to {float(dem.max()):.1f} m")
