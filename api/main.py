import json
import os

import psycopg2
from dotenv import load_dotenv
from fastapi import FastAPI

# Read-only web API for the Mangrove Watch web map.
# Run from the project folder: uvicorn api.main:app --reload

load_dotenv()  # read PG_HOST, API_DB_USER ... from .env
app = FastAPI(title="Mangrove Watch NT API")


# Opens a connection to PostGIS as the read-only "api" login
def connect():
    return psycopg2.connect(
        host=os.getenv("PG_HOST"),
        port=os.getenv("PG_PORT"),
        dbname=os.getenv("PG_DB"),
        user=os.getenv("API_DB_USER"),
        password=os.getenv("API_DB_PASSWORD"),
    )


# 1. Health check: is the API running?
@app.get("/health")
def health():
    return {"status": "ok"}


# 2. Mangrove area per year
@app.get("/area")
def area():
    conn = connect()
    cursor = conn.cursor()
    cursor.execute("SELECT year, patches, area_ha FROM results.v_area_by_year")
    rows = cursor.fetchall()
    conn.close()

    result = []
    for row in rows:
        result.append({"year": row[0], "patches": row[1], "area_ha": float(row[2])})
    return result


# 3. Gain and loss between two years
@app.get("/change")
def change():
    conn = connect()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT from_year, to_year, gain_ha, loss_ha, net_ha "
        "FROM results.v_change_by_year"
    )
    rows = cursor.fetchall()
    conn.close()

    result = []
    for row in rows:
        result.append(
            {
                "from_year": row[0],
                "to_year": row[1],
                "gain_ha": float(row[2]),
                "loss_ha": float(row[3]),
                "net_ha": float(row[4]),
            }
        )
    return result


# 4. Mangrove patches for one year, as GeoJSON for the map
@app.get("/mangroves/{year}")
def mangroves(year: int):
    conn = connect()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT area_ha, ST_AsGeoJSON(ST_Transform(geom, 4326), 6) "
        "FROM results.mangrove_extent WHERE year = %s",
        (year,),
    )
    rows = cursor.fetchall()
    conn.close()

    features = []
    for row in rows:
        feature = {
            "type": "Feature",
            "properties": {"area_ha": round(row[0], 2)},
            "geometry": json.loads(row[1]),  # text -> Python dictionary
        }
        features.append(feature)
    return {"type": "FeatureCollection", "features": features}


# 5. Gain and loss patches since the year before, as GeoJSON
@app.get("/change/{year}")
def change_patches(year: int):
    conn = connect()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT change, area_ha, ST_AsGeoJSON(ST_Transform(geom, 4326), 6) "
        "FROM results.change_event WHERE to_year = %s",
        (year,),
    )
    rows = cursor.fetchall()
    conn.close()

    features = []
    for row in rows:
        feature = {
            "type": "Feature",
            "properties": {"change": row[0], "area_ha": round(row[1], 2)},
            "geometry": json.loads(row[2]),
        }
        features.append(feature)
    return {"type": "FeatureCollection", "features": features}
