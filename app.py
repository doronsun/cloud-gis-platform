from flask import Flask, jsonify, request, render_template_string
import boto3
import os
import logging
import json
from datetime import datetime

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# AWS Configuration
s3_client = boto3.client('s3')
S3_BUCKET = os.environ.get('S3_BUCKET', 'cloud-gis-geojson-bucket-y0ob8w46')

# HTML Template with modern UI
HTML_TEMPLATE = '''
<!DOCTYPE html>
<html lang="he" dir="rtl">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Cloud GIS Platform - מערכת מיפוי גיאוגרפית</title>
    
    <!-- Bootstrap RTL -->
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.rtl.min.css" rel="stylesheet">
    <!-- Leaflet CSS -->
    <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
    <!-- Font Awesome -->
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
    <!-- Custom CSS -->
    <style>
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
        }
        
        .navbar {
            background: rgba(255, 255, 255, 0.95) !important;
            backdrop-filter: blur(10px);
            box-shadow: 0 2px 20px rgba(0,0,0,0.1);
        }
        
        .main-container {
            background: rgba(255, 255, 255, 0.95);
            border-radius: 20px;
            box-shadow: 0 20px 40px rgba(0,0,0,0.1);
            margin: 20px 0;
            overflow: hidden;
        }
        
        .map-container {
            height: 500px;
            border-radius: 15px;
            overflow: hidden;
            box-shadow: 0 10px 30px rgba(0,0,0,0.1);
        }
        
        .upload-area {
            border: 3px dashed #667eea;
            border-radius: 15px;
            padding: 40px;
            text-align: center;
            transition: all 0.3s ease;
            background: rgba(102, 126, 234, 0.05);
        }
        
        .upload-area:hover, .upload-area.dragover {
            border-color: #764ba2;
            background: rgba(118, 75, 162, 0.1);
            transform: translateY(-2px);
        }
        
        .stats-card {
            background: linear-gradient(135deg, #667eea, #764ba2);
            color: white;
            border-radius: 15px;
            padding: 20px;
            margin: 10px 0;
            box-shadow: 0 10px 30px rgba(0,0,0,0.1);
        }
        
        .file-item {
            background: white;
            border-radius: 10px;
            padding: 15px;
            margin: 10px 0;
            box-shadow: 0 5px 15px rgba(0,0,0,0.08);
            transition: all 0.3s ease;
        }
        
        .file-item:hover {
            transform: translateY(-2px);
            box-shadow: 0 10px 25px rgba(0,0,0,0.15);
        }
        
        .btn-primary {
            background: linear-gradient(135deg, #667eea, #764ba2);
            border: none;
            border-radius: 25px;
            padding: 12px 30px;
            font-weight: 600;
            transition: all 0.3s ease;
        }
        
        .btn-primary:hover {
            transform: translateY(-2px);
            box-shadow: 0 10px 25px rgba(102, 126, 234, 0.4);
        }
        
        .loading {
            display: none;
        }
        
        .loading.show {
            display: block;
        }
        
        .feature-popup {
            max-width: 300px;
        }
        
        .feature-popup h6 {
            color: #667eea;
            margin-bottom: 10px;
        }
        
        .feature-popup table {
            width: 100%;
            font-size: 0.9em;
        }
        
        .feature-popup td {
            padding: 2px 5px;
        }
        
        .feature-popup td:first-child {
            font-weight: bold;
            color: #666;
        }
    </style>
</head>
<body>
    <!-- Navigation -->
    <nav class="navbar navbar-expand-lg navbar-light">
        <div class="container">
            <a class="navbar-brand" href="#">
                <i class="fas fa-map-marked-alt text-primary me-2"></i>
                <strong>Cloud GIS Platform</strong>
            </a>
            <div class="navbar-nav ms-auto">
                <span class="navbar-text">
                    <i class="fas fa-cloud text-success me-1"></i>
                    מערכת מיפוי גיאוגרפית מבוססת ענן
                </span>
            </div>
        </div>
    </nav>

    <div class="container">
        <!-- Header -->
        <div class="row mb-4">
            <div class="col-12">
                <div class="main-container p-4">
                    <h1 class="text-center mb-3">
                        <i class="fas fa-globe-americas text-primary me-2"></i>
                        מערכת מיפוי גיאוגרפית מתקדמת
                    </h1>
                    <p class="text-center text-muted">
                        העלה קבצי GeoJSON וצפה בנתונים על מפה אינטראקטיבית
                    </p>
                </div>
            </div>
        </div>

        <!-- Upload Section -->
        <div class="row mb-4">
            <div class="col-12">
                <div class="main-container p-4">
                    <h4 class="mb-3">
                        <i class="fas fa-upload text-primary me-2"></i>
                        העלאת קובץ GeoJSON
                    </h4>
                    <div class="upload-area" id="uploadArea">
                        <i class="fas fa-cloud-upload-alt fa-3x text-primary mb-3"></i>
                        <h5>גרור קובץ GeoJSON לכאן או לחץ לבחירה</h5>
                        <p class="text-muted">תמיכה בקבצי .geojson בלבד</p>
                        <input type="file" id="fileInput" accept=".geojson" style="display: none;">
                        <button class="btn btn-primary" onclick="document.getElementById('fileInput').click()">
                            <i class="fas fa-folder-open me-2"></i>
                            בחר קובץ
                        </button>
                    </div>
                    <div class="loading mt-3" id="uploadLoading">
                        <div class="d-flex align-items-center">
                            <div class="spinner-border text-primary me-2" role="status"></div>
                            <span>מעלה קובץ...</span>
                        </div>
                    </div>
                </div>
            </div>
        </div>

        <!-- Statistics -->
        <div class="row mb-4">
            <div class="col-md-3">
                <div class="stats-card text-center">
                    <i class="fas fa-file-alt fa-2x mb-2"></i>
                    <h4 id="fileCount">0</h4>
                    <p class="mb-0">קבצים</p>
                </div>
            </div>
            <div class="col-md-3">
                <div class="stats-card text-center">
                    <i class="fas fa-map-marker-alt fa-2x mb-2"></i>
                    <h4 id="featureCount">0</h4>
                    <p class="mb-0">נקודות</p>
                </div>
            </div>
            <div class="col-md-3">
                <div class="stats-card text-center">
                    <i class="fas fa-layer-group fa-2x mb-2"></i>
                    <h4 id="layerCount">0</h4>
                    <p class="mb-0">שכבות</p>
                </div>
            </div>
            <div class="col-md-3">
                <div class="stats-card text-center">
                    <i class="fas fa-database fa-2x mb-2"></i>
                    <h4 id="dataSize">0 MB</h4>
                    <p class="mb-0">גודל נתונים</p>
                </div>
            </div>
        </div>

        <!-- Map and Files -->
        <div class="row">
            <!-- Map -->
            <div class="col-lg-8">
                <div class="main-container p-4">
                    <h4 class="mb-3">
                        <i class="fas fa-map text-primary me-2"></i>
                        מפה אינטראקטיבית
                    </h4>
                    <div id="map" class="map-container"></div>
                </div>
            </div>
            
            <!-- Files List -->
            <div class="col-lg-4">
                <div class="main-container p-4">
                    <h4 class="mb-3">
                        <i class="fas fa-list text-primary me-2"></i>
                        קבצים זמינים
                    </h4>
                    <div id="filesList">
                        <div class="loading" id="filesLoading">
                            <div class="d-flex align-items-center">
                                <div class="spinner-border text-primary me-2" role="status"></div>
                                <span>טוען קבצים...</span>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    </div>

    <!-- Scripts -->
    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/js/bootstrap.bundle.min.js"></script>
    <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
    
    <script>
        // Global variables
        let map;
        let currentLayer;
        let files = [];
        
        // Initialize map
        function initMap() {
            map = L.map('map').setView([31.7683, 35.2137], 8); // Israel center
            
            L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
                attribution: '© OpenStreetMap contributors'
            }).addTo(map);
        }
        
        // Initialize page
        document.addEventListener('DOMContentLoaded', function() {
            initMap();
            loadFiles();
            setupUploadHandlers();
        });
        
        // Setup upload handlers
        function setupUploadHandlers() {
            const uploadArea = document.getElementById('uploadArea');
            const fileInput = document.getElementById('fileInput');
            
            // Drag and drop
            uploadArea.addEventListener('dragover', function(e) {
                e.preventDefault();
                uploadArea.classList.add('dragover');
            });
            
            uploadArea.addEventListener('dragleave', function(e) {
                e.preventDefault();
                uploadArea.classList.remove('dragover');
            });
            
            uploadArea.addEventListener('drop', function(e) {
                e.preventDefault();
                uploadArea.classList.remove('dragover');
                const files = e.dataTransfer.files;
                if (files.length > 0) {
                    handleFileUpload(files[0]);
                }
            });
            
            // File input
            fileInput.addEventListener('change', function(e) {
                if (e.target.files.length > 0) {
                    handleFileUpload(e.target.files[0]);
                }
            });
        }
        
        // Handle file upload
        function handleFileUpload(file) {
            if (!file.name.endsWith('.geojson')) {
                alert('אנא בחר קובץ GeoJSON בלבד');
                return;
            }
            
            const formData = new FormData();
            formData.append('file', file);
            
            const uploadLoading = document.getElementById('uploadLoading');
            if (uploadLoading) {
                uploadLoading.classList.add('show');
            }
            
            fetch('/upload', {
                method: 'POST',
                body: formData
            })
            .then(response => response.json())
            .then(data => {
                if (uploadLoading) {
                    uploadLoading.classList.remove('show');
                }
                if (data.error) {
                    alert('שגיאה בהעלאה: ' + data.error);
                } else {
                    alert('הקובץ הועלה בהצלחה!');
                    loadFiles();
                }
            })
            .catch(error => {
                if (uploadLoading) {
                    uploadLoading.classList.remove('show');
                }
                alert('שגיאה בהעלאה: ' + error);
            });
        }
        
        // Load files from server
        function loadFiles() {
            const filesLoading = document.getElementById('filesLoading');
            if (filesLoading) {
                filesLoading.classList.add('show');
            }
            
            fetch('/files')
            .then(response => response.json())
            .then(data => {
                if (filesLoading) {
                    filesLoading.classList.remove('show');
                }
                files = data.files || [];
                displayFiles();
                updateStats();
            })
            .catch(error => {
                if (filesLoading) {
                    filesLoading.classList.remove('show');
                }
                console.error('Error loading files:', error);
            });
        }
        
        // Display files list
        function displayFiles() {
            const filesList = document.getElementById('filesList');
            
            if (files.length === 0) {
                filesList.innerHTML = '<p class="text-muted text-center">אין קבצים זמינים</p>';
                return;
            }
            
            filesList.innerHTML = files.map(file => `
                <div class="file-item">
                    <div class="d-flex justify-content-between align-items-center">
                        <div>
                            <h6 class="mb-1">
                                <i class="fas fa-file-code text-primary me-2"></i>
                                ${file.name}
                            </h6>
                            <small class="text-muted">
                                <i class="fas fa-calendar me-1"></i>
                                ${new Date(file.last_modified).toLocaleDateString('he-IL')}
                            </small>
                        </div>
                        <button class="btn btn-sm btn-primary" onclick="loadFileOnMap('${file.name}')">
                            <i class="fas fa-map-marker-alt me-1"></i>
                            הצג במפה
                        </button>
                    </div>
                    <div class="mt-2">
                        <small class="text-muted">
                            <i class="fas fa-weight-hanging me-1"></i>
                            ${(file.size / 1024).toFixed(2)} KB
                        </small>
                    </div>
                </div>
            `).join('');
        }
        
        // Load file on map
        function loadFileOnMap(filename) {
            fetch(`/file/${filename}`)
            .then(response => response.json())
            .then(data => {
                if (currentLayer) {
                    map.removeLayer(currentLayer);
                }
                
                currentLayer = L.geoJSON(data, {
                    pointToLayer: function(feature, latlng) {
                        return L.circleMarker(latlng, {
                            radius: 8,
                            fillColor: "#667eea",
                            color: "#fff",
                            weight: 2,
                            opacity: 1,
                            fillOpacity: 0.8
                        });
                    },
                    onEachFeature: function(feature, layer) {
                        if (feature.properties) {
                            const popupContent = createPopupContent(feature);
                            layer.bindPopup(popupContent);
                        }
                    }
                }).addTo(map);
                
                map.fitBounds(currentLayer.getBounds());
                updateStats();
            })
            .catch(error => {
                console.error('Error loading file:', error);
                alert('שגיאה בטעינת הקובץ');
            });
        }
        
        // Create popup content
        function createPopupContent(feature) {
            let content = '<div class="feature-popup">';
            content += '<h6><i class="fas fa-info-circle me-2"></i>פרטי הנקודה</h6>';
            content += '<table>';
            
            for (const [key, value] of Object.entries(feature.properties)) {
                content += `<tr><td>${key}:</td><td>${value}</td></tr>`;
            }
            
            content += '</table></div>';
            return content;
        }
        
        // Update statistics
        function updateStats() {
            document.getElementById('fileCount').textContent = files.length;
            
            let totalFeatures = 0;
            let totalSize = 0;
            
            files.forEach(file => {
                totalSize += file.size;
                // Estimate features based on file size (rough calculation)
                totalFeatures += Math.floor(file.size / 100);
            });
            
            document.getElementById('featureCount').textContent = totalFeatures.toLocaleString();
            document.getElementById('dataSize').textContent = (totalSize / (1024 * 1024)).toFixed(2) + ' MB';
            document.getElementById('layerCount').textContent = files.length;
        }
    </script>
</body>
</html>
'''

@app.route('/')
def index():
    """Main application page with UI"""
    return render_template_string(HTML_TEMPLATE)

@app.route('/health')
def health():
    """Health check endpoint for ALB"""
    return jsonify({
        'status': 'healthy',
        'service': 'cloud-gis-app',
        'version': '1.0.0'
    }), 200

@app.route('/files')
def list_files():
    """List all GeoJSON files in S3 bucket"""
    try:
        response = s3_client.list_objects_v2(
            Bucket=S3_BUCKET,
            Prefix=''
        )

        files = []
        if 'Contents' in response:
            for obj in response['Contents']:
                if obj['Key'].endswith('.geojson'):
                    files.append({
                        'name': obj['Key'],
                        'size': obj['Size'],
                        'last_modified': obj['LastModified'].isoformat()
                    })

        return jsonify({
            'files': files,
            'count': len(files)
        }), 200

    except Exception as e:
        logger.error(f"Error listing files: {str(e)}")
        return jsonify({
            'error': 'Failed to list files',
            'message': str(e)
        }), 500

@app.route('/file/<filename>')
def get_file(filename):
    """Get specific GeoJSON file from S3"""
    try:
        response = s3_client.get_object(
            Bucket=S3_BUCKET,
            Key=filename
        )
        
        content = response['Body'].read().decode('utf-8')
        return jsonify(json.loads(content)), 200

    except Exception as e:
        logger.error(f"Error getting file {filename}: {str(e)}")
        return jsonify({
            'error': 'Failed to get file',
            'message': str(e)
        }), 500

@app.route('/upload', methods=['POST'])
def upload_file():
    """Upload a GeoJSON file to S3"""
    try:
        if 'file' not in request.files:
            return jsonify({
                'error': 'No file provided'
            }), 400

        file = request.files['file']
        if file.filename == '':
            return jsonify({
                'error': 'No file selected'
            }), 400

        if not file.filename.endswith('.geojson'):
            return jsonify({
                'error': 'Only GeoJSON files are allowed'
            }), 400

        # Upload to S3
        s3_client.upload_fileobj(
            file,
            S3_BUCKET,
            file.filename
        )

        logger.info(f"File {file.filename} uploaded successfully")

        return jsonify({
            'message': 'File uploaded successfully',
            'filename': file.filename,
            'bucket': S3_BUCKET
        }), 200

    except Exception as e:
        logger.error(f"Error uploading file: {str(e)}")
        return jsonify({
            'error': 'Failed to upload file',
            'message': str(e)
        }), 500

@app.route('/status')
def status():
    """Application status and configuration"""
    return jsonify({
        'status': 'running',
        'environment': os.environ.get('ENVIRONMENT', 'dev'),
        's3_bucket': S3_BUCKET,
        'aws_region': os.environ.get('AWS_DEFAULT_REGION', 'eu-central-1')
    }), 200

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
