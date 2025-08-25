from flask import Flask, jsonify
import psycopg2
import os

app = Flask(__name__)

DB_HOST = os.getenv("DB_HOST", "localhost")
DB_NAME = os.getenv("DB_NAME", "cloud-gis")
DB_USER = os.getenv("DB_USER", "dbmaster")
DB_PASS = os.getenv("DB_PASS", "Admin123!")

def get_connection():
    return psycopg2.connect(host=DB_HOST, dbname=DB_NAME, user=DB_USER, password=DB_PASS)

@app.route("/health", methods=["GET"])
def health():
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1;")
        return jsonify({"message": "✅ Asterra API is healthy"}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/users", methods=["GET"])
def get_users():
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT id, name, email FROM users;")
                rows = cur.fetchall()
        users = [{"id": r[0], "name": r[1], "email": r[2]} for r in rows]
        return jsonify(users), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/geo", methods=["GET"])
def get_geo():
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT id, name, ST_X(geom) AS lon, ST_Y(geom) AS lat FROM geo_data;")
                rows = cur.fetchall()
        geo = [{"id": r[0], "name": r[1], "longitude": float(r[2]), "latitude": float(r[3])} for r in rows]
        return jsonify(geo), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/", methods=["GET"])
def root():
    return jsonify({"message": "✅ Asterra API is running"}), 200

if __name__ == "__main__":
    # לוקלי/דב — Flask dev server
    app.run(host="0.0.0.0", port=5000)

