# S3 Bucket for GeoJSON files
resource "aws_s3_bucket" "geojson_bucket" {
  bucket = "${var.project_name}-geojson-bucket-${random_string.bucket_suffix.result}"

  tags = {
    Name        = "${var.project_name}-geojson"
    Environment = var.environment
  }
}

# Random string for unique bucket name
resource "random_string" "bucket_suffix" {
  length  = 8
  special = false
  upper   = false
}

# Block public access to the bucket
resource "aws_s3_bucket_public_access_block" "geojson_bucket" {
  bucket = aws_s3_bucket.geojson_bucket.id

  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

# Bucket ownership controls
resource "aws_s3_bucket_ownership_controls" "geojson_bucket" {
  bucket = aws_s3_bucket.geojson_bucket.id

  rule {
    object_ownership = "BucketOwnerEnforced"
  }
}

# Server-side encryption
resource "aws_s3_bucket_server_side_encryption_configuration" "geojson_bucket" {
  bucket = aws_s3_bucket.geojson_bucket.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

# Versioning for file history
resource "aws_s3_bucket_versioning" "geojson_bucket" {
  bucket = aws_s3_bucket.geojson_bucket.id

  versioning_configuration {
    status = "Enabled"
  }
}

# Lifecycle policy - delete old versions after 30 days
resource "aws_s3_bucket_lifecycle_configuration" "geojson_bucket" {
  bucket = aws_s3_bucket.geojson_bucket.id

  rule {
    id     = "delete_old_versions"
    status = "Enabled"

    filter {
      prefix = ""
    }

    noncurrent_version_expiration {
      noncurrent_days = 30
    }
  }
}

# CORS configuration for web access
resource "aws_s3_bucket_cors_configuration" "geojson_bucket" {
  bucket = aws_s3_bucket.geojson_bucket.id

  cors_rule {
    allowed_headers = ["*"]
    allowed_methods = ["GET", "PUT", "POST", "DELETE"]
    allowed_origins = ["*"]
    expose_headers  = ["ETag"]
    max_age_seconds = 3000
  }
}
