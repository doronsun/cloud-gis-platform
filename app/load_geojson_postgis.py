import psycopg2
import json

# פרטי חיבור למסד הנתונים (רץ בדוקר מקומי)
conn = psycopg2.connect(
    host="localhost",   # כי הדאטהבייס רץ בלוקאל
    dbname="cloud-gis",
    user="dbmaster",
    password="Admin123!",
    port=5432
)

cur = conn.cursor()

# קריאת קובץ GeoJSON (שנמצא אצלך באותה תיקייה)
with open("data.geojson", "r") as f:
    data = json.load(f)

# מעבר על כל הנקודות בקובץ והכנסה ל-DB
for feature in data["features"]:
    name = feature["properties"].get("name", "Unknown")
    lon, lat = feature["geometry"]["coordinates"]  # GeoJSON הוא [lon, lat]

    cur.execute(
        "INSERT INTO geo_data (name, geom) VALUES (%s, ST_SetSRID(ST_MakePoint(%s, %s), 4326));",
        (name, lon, lat)
    )

conn.commit()
cur.close()
conn.close()

print("✅ GeoJSON data loaded into geo_data with PostGIS geometry!")

