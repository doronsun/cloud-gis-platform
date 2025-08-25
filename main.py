import psycopg2
import json

# חיבור ל-Postgres
conn = psycopg2.connect(
    host="cloud-gis-db.cxyq286oy8yk.eu-central-1.rds.amazonaws.com",
    dbname="cloud-gis",
    user="dbmaster",
    password="Admin123!"
)
cur = conn.cursor()

# קריאת קובץ GeoJSON מקומי (נניח הורדנו אותו מה-S3)
with open("data.geojson") as f:
    geojson = json.load(f)

# הכנסת נתונים ל-geo_data
for feature in geojson["features"]:
    name = feature["properties"].get("name", "N/A")
    properties = json.dumps(feature["properties"])
    geometry = json.dumps(feature["geometry"])
    cur.execute(
        "INSERT INTO geo_data (name, properties, geometry) VALUES (%s, %s, %s)",
        (name, properties, geometry)
    )

conn.commit()
print("✅ Data inserted into geo_data")

cur.close()
conn.close()
