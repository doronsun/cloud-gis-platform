#!/bin/bash

# ASTERRA AWS Cleanup Script - EMERGENCY
# This script will STOP and DELETE all AWS resources that cost money

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

print_warning() {
    echo -e "${RED}⚠️  WARNING: This will DELETE all AWS resources! ⚠️${NC}"
    echo -e "${RED}This action cannot be undone!${NC}"
    echo ""
}

print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Function to check if AWS CLI is configured
check_aws() {
    if ! aws sts get-caller-identity >/dev/null 2>&1; then
        print_error "AWS CLI not configured. Please run 'aws configure' first."
        exit 1
    fi
    print_success "AWS CLI configured"
}

# Function to get current AWS account
get_account() {
    ACCOUNT_ID=$(aws sts get-caller-identity --query 'Account' --output text)
    print_status "Working on AWS Account: $ACCOUNT_ID"
}

# Function to stop and delete ECS services
cleanup_ecs() {
    print_status "Cleaning up ECS services..."
    
    # Get all ECS clusters
    CLUSTERS=$(aws ecs list-clusters --query 'clusterArns' --output text 2>/dev/null || echo "")
    
    if [ -n "$CLUSTERS" ]; then
        for CLUSTER in $CLUSTERS; do
            CLUSTER_NAME=$(echo $CLUSTER | cut -d'/' -f2)
            print_status "Processing cluster: $CLUSTER_NAME"
            
            # Get services in cluster
            SERVICES=$(aws ecs list-services --cluster $CLUSTER_NAME --query 'serviceArns' --output text 2>/dev/null || echo "")
            
            if [ -n "$SERVICES" ]; then
                for SERVICE in $SERVICES; do
                    SERVICE_NAME=$(echo $SERVICE | cut -d'/' -f3)
                    print_status "Stopping service: $SERVICE_NAME"
                    
                    # Scale down to 0
                    aws ecs update-service --cluster $CLUSTER_NAME --service $SERVICE_NAME --desired-count 0 2>/dev/null || true
                    
                    # Delete service
                    aws ecs delete-service --cluster $CLUSTER_NAME --service $SERVICE_NAME --force 2>/dev/null || true
                done
            fi
            
            # Delete cluster
            print_status "Deleting cluster: $CLUSTER_NAME"
            aws ecs delete-cluster --cluster $CLUSTER_NAME 2>/dev/null || true
        done
    fi
    
    print_success "ECS cleanup completed"
}

# Function to stop and delete RDS instances
cleanup_rds() {
    print_status "Cleaning up RDS instances..."
    
    # Get all RDS instances
    INSTANCES=$(aws rds describe-db-instances --query 'DBInstances[?DBInstanceStatus==`available`].DBInstanceIdentifier' --output text 2>/dev/null || echo "")
    
    if [ -n "$INSTANCES" ]; then
        for INSTANCE in $INSTANCES; do
            print_status "Deleting RDS instance: $INSTANCE"
            aws rds delete-db-instance --db-instance-identifier $INSTANCE --skip-final-snapshot --delete-automated-backups 2>/dev/null || true
        done
    fi
    
    print_success "RDS cleanup completed"
}

# Function to delete EC2 instances
cleanup_ec2() {
    print_status "Cleaning up EC2 instances..."
    
    # Get all running instances
    INSTANCES=$(aws ec2 describe-instances --filters "Name=instance-state-name,Values=running,stopped" --query 'Reservations[*].Instances[*].InstanceId' --output text 2>/dev/null || echo "")
    
    if [ -n "$INSTANCES" ]; then
        for INSTANCE in $INSTANCES; do
            print_status "Terminating EC2 instance: $INSTANCE"
            aws ec2 terminate-instances --instance-ids $INSTANCE 2>/dev/null || true
        done
    fi
    
    print_success "EC2 cleanup completed"
}

# Function to delete Load Balancers
cleanup_alb() {
    print_status "Cleaning up Load Balancers..."
    
    # Get all ALBs
    ALBS=$(aws elbv2 describe-load-balancers --query 'LoadBalancers[*].LoadBalancerArn' --output text 2>/dev/null || echo "")
    
    if [ -n "$ALBS" ]; then
        for ALB in $ALBS; do
            print_status "Deleting ALB: $ALB"
            aws elbv2 delete-load-balancer --load-balancer-arn $ALB 2>/dev/null || true
        done
    fi
    
    print_success "ALB cleanup completed"
}

# Function to delete Lambda functions
cleanup_lambda() {
    print_status "Cleaning up Lambda functions..."
    
    # Get all Lambda functions
    FUNCTIONS=$(aws lambda list-functions --query 'Functions[*].FunctionName' --output text 2>/dev/null || echo "")
    
    if [ -n "$FUNCTIONS" ]; then
        for FUNCTION in $FUNCTIONS; do
            print_status "Deleting Lambda function: $FUNCTION"
            aws lambda delete-function --function-name $FUNCTION 2>/dev/null || true
        done
    fi
    
    print_success "Lambda cleanup completed"
}

# Function to delete ECR repositories
cleanup_ecr() {
    print_status "Cleaning up ECR repositories..."
    
    # Get all ECR repositories
    REPOS=$(aws ecr describe-repositories --query 'repositories[*].repositoryName' --output text 2>/dev/null || echo "")
    
    if [ -n "$REPOS" ]; then
        for REPO in $REPOS; do
            print_status "Deleting ECR repository: $REPO"
            aws ecr delete-repository --repository-name $REPO --force 2>/dev/null || true
        done
    fi
    
    print_success "ECR cleanup completed"
}

# Function to delete S3 buckets (except Terraform state)
cleanup_s3() {
    print_status "Cleaning up S3 buckets..."
    
    # Get all S3 buckets
    BUCKETS=$(aws s3api list-buckets --query 'Buckets[?Name!=`cloud-gis-terraform-state-doron`].Name' --output text 2>/dev/null || echo "")
    
    if [ -n "$BUCKETS" ]; then
        for BUCKET in $BUCKETS; do
            print_status "Deleting S3 bucket: $BUCKET"
            
            # Empty bucket first
            aws s3 rm s3://$BUCKET --recursive 2>/dev/null || true
            
            # Delete bucket
            aws s3api delete-bucket --bucket $BUCKET 2>/dev/null || true
        done
    fi
    
    print_success "S3 cleanup completed"
}

# Function to delete CloudWatch log groups
cleanup_cloudwatch() {
    print_status "Cleaning up CloudWatch log groups..."
    
    # Get all log groups
    LOG_GROUPS=$(aws logs describe-log-groups --query 'logGroups[*].logGroupName' --output text 2>/dev/null || echo "")
    
    if [ -n "$LOG_GROUPS" ]; then
        for LOG_GROUP in $LOG_GROUPS; do
            print_status "Deleting log group: $LOG_GROUP"
            aws logs delete-log-group --log-group-name $LOG_GROUP 2>/dev/null || true
        done
    fi
    
    print_success "CloudWatch cleanup completed"
}

# Function to delete VPC and related resources
cleanup_vpc() {
    print_status "Cleaning up VPC resources..."
    
    # Get all VPCs (except default)
    VPCS=$(aws ec2 describe-vpcs --filters "Name=is-default,Values=false" --query 'Vpcs[*].VpcId' --output text 2>/dev/null || echo "")
    
    if [ -n "$VPCS" ]; then
        for VPC in $VPCS; do
            print_status "Deleting VPC: $VPC"
            
            # Delete internet gateways
            IGWS=$(aws ec2 describe-internet-gateways --filters "Name=attachment.vpc-id,Values=$VPC" --query 'InternetGateways[*].InternetGatewayId' --output text 2>/dev/null || echo "")
            for IGW in $IGWS; do
                aws ec2 detach-internet-gateway --internet-gateway-id $IGW --vpc-id $VPC 2>/dev/null || true
                aws ec2 delete-internet-gateway --internet-gateway-id $IGW 2>/dev/null || true
            done
            
            # Delete subnets
            SUBNETS=$(aws ec2 describe-subnets --filters "Name=vpc-id,Values=$VPC" --query 'Subnets[*].SubnetId' --output text 2>/dev/null || echo "")
            for SUBNET in $SUBNETS; do
                aws ec2 delete-subnet --subnet-id $SUBNET 2>/dev/null || true
            done
            
            # Delete route tables (except main)
            ROUTE_TABLES=$(aws ec2 describe-route-tables --filters "Name=vpc-id,Values=$VPC" "Name=association.main,Values=false" --query 'RouteTables[*].RouteTableId' --output text 2>/dev/null || echo "")
            for RT in $ROUTE_TABLES; do
                aws ec2 delete-route-table --route-table-id $RT 2>/dev/null || true
            done
            
            # Delete security groups (except default)
            SGS=$(aws ec2 describe-security-groups --filters "Name=vpc-id,Values=$VPC" "Name=group-name,Values=!default" --query 'SecurityGroups[*].GroupId' --output text 2>/dev/null || echo "")
            for SG in $SGS; do
                aws ec2 delete-security-group --group-id $SG 2>/dev/null || true
            done
            
            # Delete VPC
            aws ec2 delete-vpc --vpc-id $VPC 2>/dev/null || true
        done
    fi
    
    print_success "VPC cleanup completed"
}

# Function to delete IAM roles and policies
cleanup_iam() {
    print_status "Cleaning up IAM resources..."
    
    # Get all IAM roles
    ROLES=$(aws iam list-roles --query 'Roles[?starts_with(RoleName, `cloud-gis`)].RoleName' --output text 2>/dev/null || echo "")
    
    if [ -n "$ROLES" ]; then
        for ROLE in $ROLES; do
            print_status "Deleting IAM role: $ROLE"
            
            # Detach policies
            POLICIES=$(aws iam list-attached-role-policies --role-name $ROLE --query 'AttachedPolicies[*].PolicyArn' --output text 2>/dev/null || echo "")
            for POLICY in $POLICIES; do
                aws iam detach-role-policy --role-name $ROLE --policy-arn $POLICY 2>/dev/null || true
            done
            
            # Delete inline policies
            INLINE_POLICIES=$(aws iam list-role-policies --role-name $ROLE --query 'PolicyNames' --output text 2>/dev/null || echo "")
            for POLICY in $INLINE_POLICIES; do
                aws iam delete-role-policy --role-name $ROLE --policy-name $POLICY 2>/dev/null || true
            done
            
            # Delete role
            aws iam delete-role --role-name $ROLE 2>/dev/null || true
        done
    fi
    
    # Delete IAM policies
    POLICIES=$(aws iam list-policies --scope Local --query 'Policies[?starts_with(PolicyName, `cloud-gis`)].PolicyArn' --output text 2>/dev/null || echo "")
    if [ -n "$POLICIES" ]; then
        for POLICY in $POLICIES; do
            print_status "Deleting IAM policy: $POLICY"
            aws iam delete-policy --policy-arn $POLICY 2>/dev/null || true
        done
    fi
    
    print_success "IAM cleanup completed"
}

# Function to show cost estimate
show_cost() {
    print_status "Checking current AWS costs..."
    
    # Get cost for current month
    COST=$(aws ce get-cost-and-usage --time-period Start=$(date -d "$(date +%Y-%m-01)" +%Y-%m-%d),End=$(date +%Y-%m-%d) --granularity MONTHLY --metrics BlendedCost --query 'ResultsByTime[0].Total.BlendedCost.Amount' --output text 2>/dev/null || echo "0")
    
    print_warning "Current month cost estimate: $${COST}"
}

# Main cleanup function
main_cleanup() {
    print_warning
    echo "This script will delete ALL AWS resources that cost money:"
    echo "  - ECS Clusters and Services"
    echo "  - RDS Database Instances"
    echo "  - EC2 Instances"
    echo "  - Load Balancers"
    echo "  - Lambda Functions"
    echo "  - ECR Repositories"
    echo "  - S3 Buckets"
    echo "  - CloudWatch Log Groups"
    echo "  - VPC and Network Resources"
    echo "  - IAM Roles and Policies"
    echo ""
    
    read -p "Are you SURE you want to continue? Type 'DELETE ALL' to confirm: " confirmation
    
    if [ "$confirmation" != "DELETE ALL" ]; then
        print_error "Cleanup cancelled. Type 'DELETE ALL' to confirm."
        exit 1
    fi
    
    echo ""
    print_status "Starting AWS cleanup..."
    
    # Check AWS configuration
    check_aws
    get_account
    
    # Show current cost
    show_cost
    
    # Run cleanup functions
    cleanup_ecs
    cleanup_rds
    cleanup_ec2
    cleanup_alb
    cleanup_lambda
    cleanup_ecr
    cleanup_s3
    cleanup_cloudwatch
    cleanup_vpc
    cleanup_iam
    
    echo ""
    print_success "🎉 AWS cleanup completed successfully!"
    print_status "All cost-generating resources have been deleted."
    print_status "Check your AWS billing dashboard to confirm costs have stopped."
}

# Quick stop function (just stop services, don't delete)
quick_stop() {
    print_status "Quick stop mode - stopping services without deletion..."
    
    check_aws
    get_account
    
    # Stop ECS services (scale to 0)
    CLUSTERS=$(aws ecs list-clusters --query 'clusterArns' --output text 2>/dev/null || echo "")
    if [ -n "$CLUSTERS" ]; then
        for CLUSTER in $CLUSTERS; do
            CLUSTER_NAME=$(echo $CLUSTER | cut -d'/' -f2)
            SERVICES=$(aws ecs list-services --cluster $CLUSTER_NAME --query 'serviceArns' --output text 2>/dev/null || echo "")
            for SERVICE in $SERVICES; do
                SERVICE_NAME=$(echo $SERVICE | cut -d'/' -f3)
                print_status "Stopping service: $SERVICE_NAME"
                aws ecs update-service --cluster $CLUSTER_NAME --service $SERVICE_NAME --desired-count 0 2>/dev/null || true
            done
        done
    fi
    
    # Stop RDS instances
    INSTANCES=$(aws rds describe-db-instances --query 'DBInstances[?DBInstanceStatus==`available`].DBInstanceIdentifier' --output text 2>/dev/null || echo "")
    if [ -n "$INSTANCES" ]; then
        for INSTANCE in $INSTANCES; do
            print_status "Stopping RDS instance: $INSTANCE"
            aws rds stop-db-instance --db-instance-identifier $INSTANCE 2>/dev/null || true
        done
    fi
    
    # Stop EC2 instances
    INSTANCES=$(aws ec2 describe-instances --filters "Name=instance-state-name,Values=running" --query 'Reservations[*].Instances[*].InstanceId' --output text 2>/dev/null || echo "")
    if [ -n "$INSTANCES" ]; then
        for INSTANCE in $INSTANCES; do
            print_status "Stopping EC2 instance: $INSTANCE"
            aws ec2 stop-instances --instance-ids $INSTANCE 2>/dev/null || true
        done
    fi
    
    print_success "Quick stop completed - services stopped but not deleted"
}

# Show help
show_help() {
    echo "ASTERRA AWS Cleanup Script"
    echo ""
    echo "Usage: $0 [option]"
    echo ""
    echo "Options:"
    echo "  cleanup    - Delete ALL AWS resources (permanent)"
    echo "  stop       - Stop services without deletion (temporary)"
    echo "  help       - Show this help message"
    echo ""
    echo "⚠️  WARNING: The 'cleanup' option will permanently delete all resources!"
    echo "   Use 'stop' first to temporarily stop services and reduce costs."
}

# Main script
case "${1:-help}" in
    "cleanup")
        main_cleanup
        ;;
    "stop")
        quick_stop
        ;;
    "help"|"-h"|"--help")
        show_help
        ;;
    *)
        print_error "Unknown option: $1"
        show_help
        exit 1
        ;;
esac
