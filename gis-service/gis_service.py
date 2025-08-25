from flask import Flask, request, jsonify
import geopandas as gpd
import psycopg2
import os
import logging
from shapely.geometry import shape
import json
import tempfile
from io import BytesIO

# הגדרת לוגים
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# הגדרת חיבור למסד הנתונים
DB_CONFIG = {
    'host': os.getenv('DB_HOST'),
    'database': os.getenv('DB_NAME'),
    'user': os.getenv('DB_USER'),
    'password': os.getenv('DB_PASS')
}

@app.route('/health', methods=['GET'])
def health():
    """בדיקת בריאות השירות"""
    try:
        # בדיקת חיבור למסד הנתונים
        with psycopg2.connect(**DB_CONFIG) as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1;")
        return jsonify({"status": "healthy", "service": "gis-service"}), 200
    except Exception as e:
        return jsonify({"status": "unhealthy", "error": str(e)}), 500

@app.route('/process-geojson', methods=['POST'])
def process_geojson():
    """מעבד קובץ GeoJSON ומחזיר מידע על הנתונים"""
    try:
        if 'file' not in request.files:
            return jsonify({"error": "No file provided"}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({"error": "No file selected"}), 400
        
        # קריאת הקובץ
        content = file.read()
        geojson_data = json.loads(content.decode('utf-8'))
        
        # המרה ל-GeoDataFrame
        gdf = gpd.GeoDataFrame.from_features(geojson_data['features'])
        
        # חישוב סטטיסטיקות
        stats = {
            "total_features": len(gdf),
            "geometry_types": gdf.geometry.geom_type.value_counts().to_dict(),
            "crs": str(gdf.crs) if gdf.crs else "Unknown",
            "bounds": gdf.total_bounds.tolist() if len(gdf) > 0 else None
        }
        
        # חישוב שטח (אם יש פוליגונים)
        polygons = gdf[gdf.geometry.geom_type.isin(['Polygon', 'MultiPolygon'])]
        if len(polygons) > 0:
            stats["total_area_km2"] = polygons.to_crs(epsg=3857).area.sum() / 1e6
        
        return jsonify({"success": True, "statistics": stats}), 200
        
    except Exception as e:
        logger.error(f"Error processing GeoJSON: {str(e)}")
        return jsonify({"error": str(e)}), 500

@app.route('/spatial-query', methods=['POST'])
def spatial_query():
    """מבצע שאילתה מרחבית על הנתונים במסד הנתונים"""
    try:
        data = request.get_json()
        
        if not data or 'query_type' not in data:
            return jsonify({"error": "Missing query_type parameter"}), 400
        
        query_type = data['query_type']
        
        with psycopg2.connect(**DB_CONFIG) as conn:
            with conn.cursor() as cur:
                if query_type == 'within_radius':
                    # שאילתה למציאת נקודות בטווח רדיוס
                    lat = data.get('lat')
                    lon = data.get('lon')
                    radius_km = data.get('radius_km', 10)
                    
                    if not all([lat, lon]):
                        return jsonify({"error": "Missing lat/lon parameters"}), 400
                    
                    cur.execute("""
                        SELECT id, name, ST_X(geom) as lon, ST_Y(geom) as lat,
                               ST_Distance(geom, ST_SetSRID(ST_MakePoint(%s, %s), 4326)) as distance_km
                        FROM geo_data
                        WHERE ST_DWithin(geom, ST_SetSRID(ST_MakePoint(%s, %s), 4326), %s / 111.32)
                        ORDER BY distance_km
                        LIMIT 100
                    """, (lon, lat, lon, lat, radius_km))
                    
                    results = []
                    for row in cur.fetchall():
                        results.append({
                            "id": row[0],
                            "name": row[1],
                            "longitude": float(row[2]),
                            "latitude": float(row[3]),
                            "distance_km": float(row[4])
                        })
                    
                    return jsonify({"results": results, "count": len(results)}), 200
                
                elif query_type == 'bbox':
                    # שאילתה לפי תיבת גבול
                    bbox = data.get('bbox')  # [min_lon, min_lat, max_lon, max_lat]
                    
                    if not bbox or len(bbox) != 4:
                        return jsonify({"error": "Invalid bbox parameter"}), 400
                    
                    cur.execute("""
                        SELECT id, name, ST_X(geom) as lon, ST_Y(geom) as lat
                        FROM geo_data
                        WHERE ST_Within(geom, ST_MakeEnvelope(%s, %s, %s, %s, 4326))
                        LIMIT 1000
                    """, (bbox[0], bbox[1], bbox[2], bbox[3]))
                    
                    results = []
                    for row in cur.fetchall():
                        results.append({
                            "id": row[0],
                            "name": row[1],
                            "longitude": float(row[2]),
                            "latitude": float(row[3])
                        })
                    
                    return jsonify({"results": results, "count": len(results)}), 200
                
                else:
                    return jsonify({"error": "Unsupported query_type"}), 400
                    
    except Exception as e:
        logger.error(f"Error in spatial query: {str(e)}")
        return jsonify({"error": str(e)}), 500

@app.route('/convert-format', methods=['POST'])
def convert_format():
    """ממיר פורמט של נתונים גיאוגרפיים"""
    try:
        if 'file' not in request.files:
            return jsonify({"error": "No file provided"}), 400
        
        file = request.files['file']
        target_format = request.form.get('format', 'geojson')
        
        if file.filename == '':
            return jsonify({"error": "No file selected"}), 400
        
        # קריאת הקובץ
        content = file.read()
        
        # זיהוי פורמט הקלט
        if file.filename.endswith('.geojson') or file.filename.endswith('.json'):
            gdf = gpd.read_file(BytesIO(content))
        elif file.filename.endswith('.shp'):
            gdf = gpd.read_file(BytesIO(content))
        else:
            return jsonify({"error": "Unsupported input format"}), 400
        
        # המרה לפורמט המבוקש
        if target_format == 'geojson':
            result = gdf.to_json()
        elif target_format == 'wkt':
            result = gdf.to_wkt()
        elif target_format == 'csv':
            result = gdf.to_csv(index=False)
        else:
            return jsonify({"error": "Unsupported target format"}), 400
        
        return jsonify({
            "success": True,
            "format": target_format,
            "data": result,
            "feature_count": len(gdf)
        }), 200
        
    except Exception as e:
        logger.error(f"Error converting format: {str(e)}")
        return jsonify({"error": str(e)}), 500

@app.route('/statistics', methods=['GET'])
def get_statistics():
    """מחזיר סטטיסטיקות על הנתונים במסד הנתונים"""
    try:
        with psycopg2.connect(**DB_CONFIG) as conn:
            with conn.cursor() as cur:
                # ספירת רשומות
                cur.execute("SELECT COUNT(*) FROM geo_data")
                total_records = cur.fetchone()[0]
                
                # סוגי גיאומטריה
                cur.execute("SELECT ST_GeometryType(geom), COUNT(*) FROM geo_data GROUP BY ST_GeometryType(geom)")
                geometry_types = dict(cur.fetchall())
                
                # טווח תאריכים
                cur.execute("SELECT MIN(created_at), MAX(created_at) FROM geo_data")
                date_range = cur.fetchone()
                
                # קבצים שעובדו לאחרונה
                cur.execute("""
                    SELECT file_name, status, processed_at 
                    FROM processing_logs 
                    ORDER BY processed_at DESC 
                    LIMIT 10
                """)
                recent_files = []
                for row in cur.fetchall():
                    recent_files.append({
                        "file_name": row[0],
                        "status": row[1],
                        "processed_at": row[2].isoformat() if row[2] else None
                    })
                
                return jsonify({
                    "total_records": total_records,
                    "geometry_types": geometry_types,
                    "date_range": {
                        "min": date_range[0].isoformat() if date_range[0] else None,
                        "max": date_range[1].isoformat() if date_range[1] else None
                    },
                    "recent_files": recent_files
                }), 200
                
    except Exception as e:
        logger.error(f"Error getting statistics: {str(e)}")
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8000, debug=False)
