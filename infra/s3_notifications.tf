# S3 Bucket Notification Configuration
resource "aws_s3_bucket_notification" "bucket_notification" {
  bucket = aws_s3_bucket.geojson_bucket.id

  lambda_function {
    lambda_function_arn = aws_lambda_function.geojson_processor.arn
    events              = ["s3:ObjectCreated:*"]
    filter_prefix       = ""
    filter_suffix       = ".geojson"
  }

  depends_on = [aws_lambda_permission.allow_bucket]
}

# Note: Lambda permission is already defined in lambda.tf
