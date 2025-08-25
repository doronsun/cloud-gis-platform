import json
import psycopg2
import boto3
import os
import logging
from typing import Dict, Any, List
import geopandas as gpd
from shapely.geometry import shape
import tempfile

# הגדרת לוגים
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class GeoJSONProcessor:
    def __init__(self):
        self.db_config = {
            'host': os.getenv('DB_HOST'),
            'database': os.getenv('DB_NAME'),
            'user': os.getenv('DB_USER'),
            'password': os.getenv('DB_PASSWORD')
        }
        self.s3_client = boto3.client('s3')
        self.bucket_name = os.getenv('S3_BUCKET')
    
    def validate_geojson(self, geojson_data: Dict[str, Any]) -> bool:
        """בודק אם קובץ GeoJSON תקין"""
        try:
            # בדיקת מבנה בסיסי
            if 'type' not in geojson_data:
                logger.error("GeoJSON missing 'type' field")
                return False
            
            if geojson_data['type'] != 'FeatureCollection':
                logger.error("GeoJSON must be FeatureCollection")
                return False
            
            if 'features' not in geojson_data:
                logger.error("GeoJSON missing 'features' field")
                return False
            
            # בדיקת כל feature
            for i, feature in enumerate(geojson_data['features']):
                if 'geometry' not in feature:
                    logger.error(f"Feature {i} missing geometry")
                    return False
                
                if 'properties' not in feature:
                    logger.error(f"Feature {i} missing properties")
                    return False
            
            logger.info("GeoJSON validation successful")
            return True
            
        except Exception as e:
            logger.error(f"GeoJSON validation failed: {str(e)}")
            return False
    
    def create_tables(self):
        """יוצר טבלאות במסד הנתונים אם הן לא קיימות"""
        try:
            with psycopg2.connect(**self.db_config) as conn:
                with conn.cursor() as cur:
                    # טבלת נתונים גיאוגרפיים
                    cur.execute("""
                        CREATE TABLE IF NOT EXISTS geo_data (
                            id SERIAL PRIMARY KEY,
                            name VARCHAR(255),
                            properties JSONB,
                            geom GEOMETRY(GEOMETRY, 4326),
                            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                        );
                    """)
                    
                    # טבלת לוגים
                    cur.execute("""
                        CREATE TABLE IF NOT EXISTS processing_logs (
                            id SERIAL PRIMARY KEY,
                            file_name VARCHAR(255),
                            status VARCHAR(50),
                            message TEXT,
                            processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                        );
                    """)
                    
                    conn.commit()
                    logger.info("Database tables created successfully")
                    
        except Exception as e:
            logger.error(f"Failed to create tables: {str(e)}")
            raise
    
    def process_geojson(self, geojson_data: Dict[str, Any], file_name: str) -> bool:
        """מעבד קובץ GeoJSON ומעלה אותו למסד הנתונים"""
        try:
            # יצירת טבלאות אם לא קיימות
            self.create_tables()
            
            # בדיקת תקינות
            if not self.validate_geojson(geojson_data):
                self.log_processing(file_name, "FAILED", "GeoJSON validation failed")
                return False
            
            with psycopg2.connect(**self.db_config) as conn:
                with conn.cursor() as cur:
                    features_processed = 0
                    
                    for feature in geojson_data['features']:
                        try:
                            # חילוץ נתונים
                            properties = feature.get('properties', {})
                            name = properties.get('name', f'Feature_{features_processed}')
                            geometry = feature['geometry']
                            
                            # המרה ל-WKT (Well-Known Text)
                            shapely_geom = shape(geometry)
                            wkt = shapely_geom.wkt
                            
                            # הכנסה למסד הנתונים
                            cur.execute("""
                                INSERT INTO geo_data (name, properties, geom)
                                VALUES (%s, %s, ST_GeomFromText(%s, 4326))
                            """, (name, json.dumps(properties), wkt))
                            
                            features_processed += 1
                            
                        except Exception as e:
                            logger.error(f"Failed to process feature {features_processed}: {str(e)}")
                            continue
                    
                    conn.commit()
                    logger.info(f"Successfully processed {features_processed} features from {file_name}")
                    self.log_processing(file_name, "SUCCESS", f"Processed {features_processed} features")
                    return True
                    
        except Exception as e:
            logger.error(f"Failed to process GeoJSON: {str(e)}")
            self.log_processing(file_name, "FAILED", str(e))
            return False
    
    def log_processing(self, file_name: str, status: str, message: str):
        """מתעד את תהליך העיבוד"""
        try:
            with psycopg2.connect(**self.db_config) as conn:
                with conn.cursor() as cur:
                    cur.execute("""
                        INSERT INTO processing_logs (file_name, status, message)
                        VALUES (%s, %s, %s)
                    """, (file_name, status, message))
                    conn.commit()
        except Exception as e:
            logger.error(f"Failed to log processing: {str(e)}")
    
    def download_from_s3(self, file_key: str) -> Dict[str, Any]:
        """מוריד קובץ מ-S3"""
        try:
            response = self.s3_client.get_object(Bucket=self.bucket_name, Key=file_key)
            geojson_data = json.loads(response['Body'].read().decode('utf-8'))
            logger.info(f"Successfully downloaded {file_key} from S3")
            return geojson_data
        except Exception as e:
            logger.error(f"Failed to download {file_key} from S3: {str(e)}")
            raise

def lambda_handler(event, context):
    """Lambda handler function"""
    try:
        # חילוץ פרטי הקובץ מה-event
        s3_event = event['Records'][0]['s3']
        bucket = s3_event['bucket']['name']
        file_key = s3_event['object']['key']
        
        logger.info(f"Processing file: {file_key} from bucket: {bucket}")
        
        # יצירת מעבד
        processor = GeoJSONProcessor()
        
        # הורדה מ-S3
        geojson_data = processor.download_from_s3(file_key)
        
        # עיבוד הקובץ
        success = processor.process_geojson(geojson_data, file_key)
        
        if success:
            logger.info(f"Successfully processed {file_key}")
            return {
                'statusCode': 200,
                'body': json.dumps(f'Successfully processed {file_key}')
            }
        else:
            logger.error(f"Failed to process {file_key}")
            return {
                'statusCode': 500,
                'body': json.dumps(f'Failed to process {file_key}')
            }
            
    except Exception as e:
        logger.error(f"Lambda handler error: {str(e)}")
        return {
            'statusCode': 500,
            'body': json.dumps(f'Error: {str(e)}')
        }

if __name__ == "__main__":
    # לבדיקה מקומית
    processor = GeoJSONProcessor()
    with open('data.geojson', 'r') as f:
        geojson_data = json.load(f)
    processor.process_geojson(geojson_data, 'test.geojson')
