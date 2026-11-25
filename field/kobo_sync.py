import os

import psycopg2
import requests
from dotenv import load_dotenv

# Copies field points from KoboToolbox into PostGIS (field.field_plot)
# and their photos into {MW_DATA_DIR}/field/photos.
# Safe to re-run: points saved before are skipped.
# Run from the project folder: python field/kobo_sync.py

load_dotenv()
kobo_url = os.getenv("KOBO_URL")
asset_uid = os.getenv("KOBO_ASSET_UID")
headers = {"Authorization": "Token " + os.getenv("KOBO_TOKEN")}  # the API key
photo_dir = os.path.join(os.getenv("MW_DATA_DIR"), "field", "photos")
os.makedirs(photo_dir, exist_ok=True)

# 1. Get the answers to our form from Kobo (up to 1000 in one request)
url = f"{kobo_url}/api/v2/assets/{asset_uid}/data/?format=json&limit=1000"
response = requests.get(url, headers=headers, timeout=60)
response.raise_for_status()  # stop here if the token or UID is wrong
records = response.json()["results"]
print("Answers in Kobo:", len(records))

# 2. Connect to PostGIS
conn = psycopg2.connect(
    host=os.getenv("PG_HOST"),
    port=os.getenv("PG_PORT"),
    dbname=os.getenv("PG_DB"),
    user=os.getenv("PG_USER"),
    password=os.getenv("PG_PASSWORD"),
)
cursor = conn.cursor()

# The point comes as GPS degrees (EPSG:4326); PostGIS converts it to EPSG:7852.
# ON CONFLICT skips a point that was saved before.
sql = """
INSERT INTO field.field_plot
    (kobo_id, visit_date, observer, is_mangrove, photo_file, notes,
     submitted_at, geom)
VALUES (%s, %s, %s, %s, %s, %s, %s,
        ST_Transform(ST_SetSRID(ST_MakePoint(%s, %s), 4326), 7852))
ON CONFLICT (kobo_id) DO NOTHING
"""

# 3. Save each answer, and the photo of each new point
new_points = 0
for record in records:
    lat, lon = record["_geolocation"]
    row = (
        record["_id"],
        record["visit_date"],
        record["observer"],
        record["is_mangrove"] == "yes",  # "yes" -> True, "no" -> False
        record.get("photo"),  # None if no photo
        record.get("notes"),  # None if no notes
        record["_submission_time"] + "+00:00",  # Kobo's clock is UTC
        lon,  # longitude first (x, then y)
        lat,
    )
    cursor.execute(sql, row)

    if cursor.rowcount == 0:
        continue  # saved before: skip it
    new_points += 1

    for attachment in record["_attachments"]:
        photo = requests.get(attachment["download_url"], headers=headers, timeout=120)
        photo.raise_for_status()
        path = os.path.join(photo_dir, attachment["media_file_basename"])
        with open(path, "wb") as file:
            file.write(photo.content)
        print("Photo saved:", path)

conn.commit()
conn.close()
print("New points saved:", new_points)
