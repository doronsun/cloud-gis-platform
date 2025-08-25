import json
import boto3
# import # psycopg2
import logging
import os
from datetime import datetime
import geojson

# Configure logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# AWS clients
s3_client = boto3.client('s3')

# Database configuration
DB_HOST = os.environ.get('DB_HOST')
DB_NAME = os.environ.get('DB_NAME', 'cloud-gis_db')
DB_USER = os.environ.get('DB_USER', 'cloud-gis_admin')
DB_PASSWORD = os.environ.get('DB_PASSWORD', 'cloud-gis_password123')
DB_PORT = os.environ.get('DB_PORT', '5432')

def create_database_connection():
    """Create a connection to the PostgreSQL database"""
    try:
        connection = # psycopg2.connect(
            host=DB_HOST,
            database=DB_NAME,
            user=DB_USER,
            password=DB_PASSWORD,
            port=DB_PORT
        )
        return connection
    except Exception as e:
        logger.error(f"Database connection error: {str(e)}")
        return None

def create_geojson_table(connection):
    """Create the geojson_features table if it doesn't exist"""
    try:
        cursor = connection.cursor()
        
        # Create table for GeoJSON features
        create_table_sql = """
        CREATE TABLE IF NOT EXISTS geojson_features (
            id SERIAL PRIMARY KEY,
            feature_id VARCHAR(255),
            feature_type VARCHAR(50),
            geometry_type VARCHAR(50),
            coordinates JSONB,
            properties JSONB,
            file_name VARCHAR(255),
            processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """
        
        cursor.execute(create_table_sql)
        connection.commit()
        cursor.close()
        logger.info("GeoJSON features table created/verified successfully")
        return True
        
    except Exception as e:
        logger.error(f"Error creating table: {str(e)}")
        return False

def insert_feature_to_db(connection, feature_data):
    """Insert a GeoJSON feature into the database"""
    try:
        cursor = connection.cursor()
        
        insert_sql = """
        INSERT INTO geojson_features 
        (feature_id, feature_type, geometry_type, coordinates, properties, file_name)
        VALUES (%s, %s, %s, %s, %s, %s)
        """
        
        cursor.execute(insert_sql, (
            feature_data['feature_id'],
            feature_data['feature_type'],
            feature_data['geometry_type'],
            json.dumps(feature_data['coordinates']),
            json.dumps(feature_data['properties']),
            feature_data['file_name']
        ))
        
        connection.commit()
        cursor.close()
        return True
        
    except Exception as e:
        logger.error(f"Error inserting feature: {str(e)}")
        return False

def process_geojson_file(bucket_name, file_key):
    """Process a GeoJSON file and store features in database"""
    try:
        # Download file from S3
        logger.info(f"Downloading file {file_key} from bucket {bucket_name}")
        response = s3_client.get_object(Bucket=bucket_name, Key=file_key)
        file_content = response['Body'].read().decode('utf-8')

        # Parse GeoJSON
        geojson_data = json.loads(file_content)

        if geojson_data.get('type') != 'FeatureCollection':
            logger.error("File is not a FeatureCollection")
            return False

        # Connect to database
        connection = create_database_connection()
        if not connection:
            logger.error("Failed to connect to database")
            return False

        # Create table if needed
        if not create_geojson_table(connection):
            logger.error("Failed to create/verify table")
            connection.close()
            return False

        features_processed = 0
        features_inserted = 0

        # Process each feature
        for feature in geojson_data.get('features', []):
            try:
                feature_id = feature.get('id', f"feature_{features_processed}")
                feature_type = feature.get('type', 'Feature')
                geometry = feature.get('geometry', {})
                geometry_type = geometry.get('type', 'Unknown')
                coordinates = geometry.get('coordinates', [])
                properties = feature.get('properties', {})

                # Prepare feature data for database
                feature_data = {
                    'feature_id': str(feature_id),
                    'feature_type': feature_type,
                    'geometry_type': geometry_type,
                    'coordinates': coordinates,
                    'properties': properties,
                    'file_name': file_key
                }

                # Insert into database
                if insert_feature_to_db(connection, feature_data):
                    features_inserted += 1
                    logger.info(f"Inserted feature {feature_id}: type={geometry_type}")
                else:
                    logger.error(f"Failed to insert feature {feature_id}")

                features_processed += 1

            except Exception as e:
                logger.error(f"Error processing feature {features_processed}: {str(e)}")
                continue

        connection.close()
        logger.info(f"Successfully processed {features_processed} features, inserted {features_inserted} to database from {file_key}")
        return True

    except Exception as e:
        logger.error(f"Error processing file {file_key}: {str(e)}")
        return False

def lambda_handler(event, context):
    """Main Lambda handler function"""
    try:
        logger.info(f"Lambda triggered with event: {json.dumps(event)}")

        # Process S3 event
        for record in event.get('Records', []):
            if record.get('eventSource') == 'aws:s3':
                bucket_name = record['s3']['bucket']['name']
                file_key = record['s3']['object']['key']

                logger.info(f"Processing S3 event for file: {file_key}")

                # Only process .geojson files
                if file_key.endswith('.geojson'):
                    success = process_geojson_file(bucket_name, file_key)
                    if success:
                        logger.info(f"Successfully processed {file_key}")
                    else:
                        logger.error(f"Failed to process {file_key}")
                else:
                    logger.info(f"Skipping non-GeoJSON file: {file_key}")

        return {
            'statusCode': 200,
            'body': json.dumps({
                'message': 'GeoJSON processing completed',
                'processed_files': len(event.get('Records', []))
            })
        }

    except Exception as e:
        logger.error(f"Lambda handler error: {str(e)}")
        return {
            'statusCode': 500,
            'body': json.dumps({
                'error': 'Internal server error',
                'message': str(e)
            })
        }

