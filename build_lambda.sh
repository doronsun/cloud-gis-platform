#!/bin/bash

echo "🔨 Building Lambda deployment package..."

# Create a temporary directory for building
BUILD_DIR="lambda_build"
rm -rf $BUILD_DIR
mkdir -p $BUILD_DIR

# Copy the Lambda function code
cp lambda_function.py $BUILD_DIR/index.py

# Install dependencies in the build directory
pip install -r requirements.txt -t $BUILD_DIR

# Create the ZIP file
cd $BUILD_DIR
zip -r ../lambda_function.zip .
cd ..

# Clean up
rm -rf $BUILD_DIR

echo "✅ Lambda package created: lambda_function.zip"
echo "📦 Package size: $(du -h lambda_function.zip | cut -f1)"
