#!/bin/bash

# ASTERRA DevOps Project - Main Deployment Script
# This script deploys the entire infrastructure and applications

set -e  # Exit on any error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
PROJECT_NAME="cloud-gis"
AWS_REGION="eu-central-1"
ENVIRONMENT="dev"

# Function to print colored output
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Function to check if command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Function to check prerequisites
check_prerequisites() {
    print_status "Checking prerequisites..."
    
    local missing_tools=()
    
    if ! command_exists terraform; then
        missing_tools+=("terraform")
    fi
    
    if ! command_exists docker; then
        missing_tools+=("docker")
    fi
    
    if ! command_exists aws; then
        missing_tools+=("aws-cli")
    fi
    
    if ! command_exists python3; then
        missing_tools+=("python3")
    fi
    
    if [ ${#missing_tools[@]} -ne 0 ]; then
        print_error "Missing required tools: ${missing_tools[*]}"
        print_status "Please install the missing tools and try again."
        exit 1
    fi
    
    print_success "All prerequisites are installed"
}

# Function to configure AWS
configure_aws() {
    print_status "Configuring AWS..."
    
    if ! aws sts get-caller-identity >/dev/null 2>&1; then
        print_warning "AWS credentials not configured. Please run 'aws configure' first."
        aws configure
    fi
    
    print_success "AWS configured successfully"
}

# Function to create S3 bucket for Terraform state
create_terraform_state_bucket() {
    print_status "Creating S3 bucket for Terraform state..."
    
    local bucket_name="cloud-gis-terraform-state-doron"
    
    if ! aws s3 ls "s3://$bucket_name" >/dev/null 2>&1; then
        aws s3 mb "s3://$bucket_name" --region "$AWS_REGION"
        aws s3api put-bucket-versioning --bucket "$bucket_name" --versioning-configuration Status=Enabled
        aws s3api put-bucket-encryption --bucket "$bucket_name" --server-side-encryption-configuration '{
            "Rules": [
                {
                    "ApplyServerSideEncryptionByDefault": {
                        "SSEAlgorithm": "AES256"
                    }
                }
            ]
        }'
        print_success "Terraform state bucket created: $bucket_name"
    else
        print_status "Terraform state bucket already exists: $bucket_name"
    fi
}

# Function to deploy infrastructure
deploy_infrastructure() {
    print_status "Deploying infrastructure with Terraform..."
    
    cd infra
    
    # Initialize Terraform
    print_status "Initializing Terraform..."
    terraform init
    
    # Plan Terraform
    print_status "Planning Terraform deployment..."
    terraform plan -out=tfplan
    
    # Apply Terraform
    print_status "Applying Terraform configuration..."
    terraform apply -auto-approve tfplan
    
    cd ..
    
    print_success "Infrastructure deployed successfully"
}

# Function to build and push Docker images
build_and_push_images() {
    print_status "Building and pushing Docker images..."
    
    # Get ECR repository URLs
    local app_repo_url=$(aws ecr describe-repositories --repository-names "${PROJECT_NAME}-app" --query 'repositories[0].repositoryUri' --output text 2>/dev/null || echo "")
    local gis_repo_url=$(aws ecr describe-repositories --repository-names "${PROJECT_NAME}-gis" --query 'repositories[0].repositoryUri' --output text 2>/dev/null || echo "")
    
    if [ -n "$app_repo_url" ]; then
        print_status "Building and pushing application image..."
        cd app
        aws ecr get-login-password --region "$AWS_REGION" | docker login --username AWS --password-stdin "$app_repo_url"
        docker build -t "$app_repo_url:latest" .
        docker push "$app_repo_url:latest"
        cd ..
        print_success "Application image pushed successfully"
    fi
    
    if [ -n "$gis_repo_url" ]; then
        print_status "Building and pushing GIS service image..."
        cd gis-service
        aws ecr get-login-password --region "$AWS_REGION" | docker login --username AWS --password-stdin "$gis_repo_url"
        docker build -t "$gis_repo_url:latest" .
        docker push "$gis_repo_url:latest"
        cd ..
        print_success "GIS service image pushed successfully"
    fi
}

# Function to deploy applications
deploy_applications() {
    print_status "Deploying applications..."
    
    # Update ECS services
    aws ecs update-service --cluster "${PROJECT_NAME}-cluster" --service "${PROJECT_NAME}-service" --force-new-deployment
    
    print_success "Applications deployed successfully"
}

# Function to run tests
run_tests() {
    print_status "Running tests..."
    
    cd app
    
    # Install test dependencies
    pip install pytest pytest-cov
    
    # Run tests
    python -m pytest tests/ -v --cov=. --cov-report=html
    
    cd ..
    
    print_success "Tests completed successfully"
}

# Function to show deployment status
show_status() {
    print_status "Deployment Status:"
    echo "=================="
    
    # Show ALB URL
    local alb_url=$(aws elbv2 describe-load-balancers --names "${PROJECT_NAME}-alb" --query 'LoadBalancers[0].DNSName' --output text 2>/dev/null || echo "Not available")
    echo "Application URL: http://$alb_url"
    
    # Show ECS service status
    local service_status=$(aws ecs describe-services --cluster "${PROJECT_NAME}-cluster" --services "${PROJECT_NAME}-service" --query 'services[0].status' --output text 2>/dev/null || echo "Not available")
    echo "ECS Service Status: $service_status"
    
    # Show RDS status
    local rds_status=$(aws rds describe-db-instances --db-instance-identifier "${PROJECT_NAME}-db" --query 'DBInstances[0].DBInstanceStatus' --output text 2>/dev/null || echo "Not available")
    echo "RDS Status: $rds_status"
    
    echo "=================="
}

# Function to clean up (destroy infrastructure)
cleanup() {
    print_warning "This will destroy all infrastructure. Are you sure? (y/N)"
    read -r response
    if [[ "$response" =~ ^([yY][eE][sS]|[yY])$ ]]; then
        print_status "Destroying infrastructure..."
        cd infra
        terraform destroy -auto-approve
        cd ..
        print_success "Infrastructure destroyed successfully"
    else
        print_status "Cleanup cancelled"
    fi
}

# Main function
main() {
    echo "=========================================="
    echo "  ASTERRA DevOps Project Deployment"
    echo "=========================================="
    echo ""
    
    case "${1:-deploy}" in
        "deploy")
            check_prerequisites
            configure_aws
            create_terraform_state_bucket
            deploy_infrastructure
            build_and_push_images
            deploy_applications
            show_status
            ;;
        "test")
            run_tests
            ;;
        "cleanup")
            cleanup
            ;;
        "status")
            show_status
            ;;
        "help"|"-h"|"--help")
            echo "Usage: $0 [command]"
            echo ""
            echo "Commands:"
            echo "  deploy   - Deploy entire infrastructure and applications (default)"
            echo "  test     - Run tests only"
            echo "  cleanup  - Destroy all infrastructure"
            echo "  status   - Show deployment status"
            echo "  help     - Show this help message"
            ;;
        *)
            print_error "Unknown command: $1"
            echo "Use '$0 help' for usage information"
            exit 1
            ;;
    esac
}

# Run main function with all arguments
main "$@"
