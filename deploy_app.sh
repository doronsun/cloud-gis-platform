#!/bin/bash

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}🚀 Deploying ASTERRA Application to ECS${NC}"

# Get ECR repository URL from Terraform output
ECR_REPO=$(cd infra && terraform output -raw ecr_repository_url)
AWS_REGION=$(cd infra && terraform output -raw aws_region 2>/dev/null || echo "eu-central-1")

echo -e "${YELLOW}📦 ECR Repository: ${ECR_REPO}${NC}"
echo -e "${YELLOW}🌍 AWS Region: ${AWS_REGION}${NC}"

# Login to ECR
echo -e "${GREEN}🔐 Logging in to ECR...${NC}"
aws ecr get-login-password --region ${AWS_REGION} | docker login --username AWS --password-stdin ${ECR_REPO}

if [ $? -ne 0 ]; then
    echo -e "${RED}❌ Failed to login to ECR${NC}"
    exit 1
fi

# Build Docker image
echo -e "${GREEN}🔨 Building Docker image...${NC}"
docker build -t ${ECR_REPO}:latest .

if [ $? -ne 0 ]; then
    echo -e "${RED}❌ Failed to build Docker image${NC}"
    exit 1
fi

# Push to ECR
echo -e "${GREEN}📤 Pushing image to ECR...${NC}"
docker push ${ECR_REPO}:latest

if [ $? -ne 0 ]; then
    echo -e "${RED}❌ Failed to push image to ECR${NC}"
    exit 1
fi

# Get ALB DNS name
ALB_DNS=$(cd infra && terraform output -raw alb_dns_name)

echo -e "${GREEN}✅ Deployment completed successfully!${NC}"
echo -e "${YELLOW}🌐 Application URL: http://${ALB_DNS}${NC}"
echo -e "${YELLOW}📋 Health Check: http://${ALB_DNS}/health${NC}"
echo -e "${YELLOW}📁 Files List: http://${ALB_DNS}/files${NC}"
echo -e "${YELLOW}📊 Status: http://${ALB_DNS}/status${NC}"

echo -e "${GREEN}🎉 Your ASTERRA application is now running on ECS!${NC}"
