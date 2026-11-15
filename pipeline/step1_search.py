import json
from pystac_client import Client
import os
import psycopg2
from dotenv import load_dotenv
from pathlib import Path
import odc.stac
import rioxarray  # noqa: F401  (adds the .rio save tools to xarray)
from shapely.geometry import shape

# 1 Open the area file and read it
file = open("data/aoi/darwin_harbour.geojson")
aoi = json.load(file)
file.close()

# 2. Take the shape out of the file
features = aoi["features"]
first_feature = features[0]
area = first_feature["geometry"]

# 3. Connect to the catalogue
url = "https://earth-search.aws.element84.com/v1"
catalog = Client.open(url)

# 4. Set what we want
satellite = "sentinel-2-l2a"
dates = "2024-05-01/2024-10-31"
max_cloud = 30

# 5. Search
search = catalog.search(
    collections=[satellite],
    intersects=area,
    datetime=dates,
    query={"eo:cloud_cover": {"lt": max_cloud}},
)
# 6. Collect the results
items = list(search.items())
count = len(items)
print("Found", count, "images")

# 7. Print each image
for item in items:
    date = item.datetime.date()
    cloud = item.properties["eo:cloud_cover"]
    image_id = item.id
    print(date, cloud, image_id)

# 8. Connect to PostGIS
load_dotenv()
conn = psycopg2.connect(
    host=os.getenv("PG_HOST"),
    port=os.getenv("PG_PORT"),
    dbname=os.getenv("PG_DB"),
    user=os.getenv("PG_USER"),
    password=os.getenv("PG_PASSWORD"),
)
cursor = conn.cursor()

# 9. The SQL to save one image
sql = """
INSERT INTO catalogue.scene (stac_id, acquired, cloud_pct, geom)
VALUES (%s, %s, %s,
        ST_Transform(ST_Multi(ST_SetSRID(ST_GeomFromGeoJSON(%s), 4326)), 7852))
ON CONFLICT (stac_id) DO NOTHING
"""

# 10. Save each image
for item in items:
    image_id = item.id
    date = item.datetime
    cloud = item.properties["eo:cloud_cover"]
    footprint = json.dumps(item.geometry)
    cursor.execute(sql, (image_id, date, cloud, footprint))

# 11. Make it permanent and close
conn.commit()
cursor.close()
conn.close()
print("Saved to catalogue.scene")

# 12. Load the five bands for our area onto one 10 m grid
odc.stac.configure_rio(cloud_defaults=True)  # good GDAL settings for reading over the internet
bands = ["green", "red", "nir", "swir16", "scl"]
ds = odc.stac.load(
    items,
    bands=bands,
    crs="EPSG:7852",            # GDA2020 / MGA zone 52
    resolution=10,              # 10 m pixels
    bbox=shape(area).bounds,    # the area's edges: west, south, east, north
    groupby="solar_day",        # join the two tiles of each day
    resampling={"scl": "nearest", "*": "bilinear"},  # never blend class codes
    chunks={},                  # lazy: read pixels only when saving
)
print(ds)

# 13. Save one GeoTIFF per day
out_dir = Path(os.getenv("MW_DATA_DIR")) / "raw" / "s2" / "2024"
out_dir.mkdir(parents=True, exist_ok=True)

for i in range(ds.sizes["time"]):
    day = ds.isel(time=i)                                # pick day number i
    date = day.time.dt.strftime("%Y%m%d").item()         # e.g. "20240503"
    path = out_dir / f"s2_eastarm_{date}.tif"

    if path.exists():                                    # already saved: skip it
        print("Skip", path.name)
        continue

    stack = day.to_array("band")                         # 5 bands -> one 5-band array
    stack.attrs["long_name"] = bands                     # store band names in the file
    stack = stack.rio.write_nodata(0)                    # 0 means "no data"
    stack.rio.to_raster(path, compress="deflate")        # read from AWS and write the file
    print("Saved", path.name)