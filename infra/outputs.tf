# VPC Outputs
output "vpc_id" {
  description = "ID of the VPC"
  value       = aws_vpc.main.id
}

output "vpc_cidr_block" {
  description = "CIDR block of the VPC"
  value       = aws_vpc.main.cidr_block
}

output "public_subnet_id" {
  description = "ID of the public subnet"
  value       = aws_subnet.public.id
}

output "private_subnet_1_id" {
  description = "ID of the first private subnet"
  value       = aws_subnet.private_1.id
}

output "private_subnet_2_id" {
  description = "ID of the second private subnet"
  value       = aws_subnet.private_2.id
}

output "internet_gateway_id" {
  description = "ID of the Internet Gateway"
  value       = aws_internet_gateway.main.id
}

# S3 Outputs
output "s3_bucket_name" {
  description = "Name of the S3 bucket for GeoJSON files"
  value       = aws_s3_bucket.geojson_bucket.bucket
}

output "s3_bucket_arn" {
  description = "ARN of the S3 bucket"
  value       = aws_s3_bucket.geojson_bucket.arn
}

# RDS Outputs
output "rds_endpoint" {
  description = "RDS PostgreSQL endpoint"
  value       = aws_db_instance.postgres.endpoint
}

output "rds_database_name" {
  description = "RDS database name"
  value       = aws_db_instance.postgres.db_name
}

output "rds_username" {
  description = "RDS database username"
  value       = aws_db_instance.postgres.username
}

# Lambda Outputs
output "lambda_function_name" {
  description = "Name of the Lambda function"
  value       = aws_lambda_function.geojson_processor.function_name
}

output "lambda_function_arn" {
  description = "ARN of the Lambda function"
  value       = aws_lambda_function.geojson_processor.arn
}

# ECR Outputs
output "ecr_repository_url" {
  description = "URL of the ECR repository"
  value       = aws_ecr_repository.app.repository_url
}

output "ecr_repository_name" {
  description = "Name of the ECR repository"
  value       = aws_ecr_repository.app.name
}

# ALB Outputs
output "alb_dns_name" {
  description = "DNS name of the Application Load Balancer"
  value       = aws_lb.app.dns_name
}

output "alb_arn" {
  description = "ARN of the Application Load Balancer"
  value       = aws_lb.app.arn
}

# ECS Outputs
output "ecs_cluster_name" {
  description = "Name of the ECS cluster"
  value       = aws_ecs_cluster.main.name
}

output "ecs_cluster_arn" {
  description = "ARN of the ECS cluster"
  value       = aws_ecs_cluster.main.arn
}

output "ecs_service_name" {
  description = "Name of the ECS service"
  value       = aws_ecs_service.app.name
}

# Deployment Instructions
output "deployment_instructions" {
  description = "Instructions for deploying the infrastructure"
  value = <<-EOT
    🚀 VPC + S3 + RDS + Lambda + ECS + ALB Infrastructure Deployed Successfully!
    
    📋 Current Resources:
    1. VPC ID: ${aws_vpc.main.id}
    2. Public Subnet: ${aws_subnet.public.id}
    3. Private Subnets: ${aws_subnet.private_1.id}, ${aws_subnet.private_2.id}
    4. S3 Bucket: ${aws_s3_bucket.geojson_bucket.bucket}
    5. RDS PostgreSQL: ${aws_db_instance.postgres.endpoint}
    6. Lambda Function: ${aws_lambda_function.geojson_processor.function_name}
    7. ECR Repository: ${aws_ecr_repository.app.repository_url}
    8. ECS Cluster: ${aws_ecs_cluster.main.name}
    9. Application Load Balancer: ${aws_lb.app.dns_name}
    
    🔧 To continue building:
    - Create Docker image and push to ECR
    - Deploy application to ECS
    - Set up CI/CD pipeline
    
    💰 Cost: VPC + S3 (up to 5GB) + RDS (750h/month) + Lambda (1M requests/month) + ECS (750h/month) + ALB (750h/month) = FREE
    
    🛡️ Security Features:
    - S3 bucket is private (no public access)
    - RDS is in private subnet (no internet access)
    - Lambda runs in private subnets
    - ECS runs in private subnets
    - ALB in public subnet with restricted access
    - Server-side encryption enabled
    - IAM roles with least privilege
    
    ⚡ Lambda Function:
    - Automatically triggered when .geojson files are uploaded to S3
    - Processes files and loads data into PostgreSQL
    - Runs in VPC for secure database access
    
    🐳 ECS Fargate:
    - Serverless container platform
    - Auto-scaling based on demand
    - Health checks and load balancing
    - Secure communication with RDS and S3
    
    🌐 Application Load Balancer:
    - Public access point for the application
    - Health checks and traffic distribution
    - SSL termination (when configured)
    
    📁 To test the system:
    1. Build and push Docker image:
       aws ecr get-login-password --region ${var.aws_region} | docker login --username AWS --password-stdin ${aws_ecr_repository.app.repository_url}
       docker build -t ${aws_ecr_repository.app.repository_url}:latest .
       docker push ${aws_ecr_repository.app.repository_url}:latest
    
    2. Access the application:
       http://${aws_lb.app.dns_name}
    
    3. Upload a GeoJSON file:
       aws s3 cp data.geojson s3://${aws_s3_bucket.geojson_bucket.bucket}/
    
    4. Check Lambda logs:
       aws logs describe-log-groups --log-group-name-prefix "/aws/lambda/${aws_lambda_function.geojson_processor.function_name}"
    
    5. Connect to database:
       psql -h ${aws_db_instance.postgres.endpoint} -U ${aws_db_instance.postgres.username} -d ${aws_db_instance.postgres.db_name}
    
    🗄️ Database table created: geojson_features
  EOT
}
