variable "aws_region" {
  description = "AWS region"
  type        = string
  default     = "eu-central-1"
}

variable "project_name" {
  description = "Name of the project"
  type        = string
  default     = "cloud-gis"
}

variable "environment" {
  description = "Environment name"
  type        = string
  default     = "dev"
}

# VPC Configuration
variable "vpc_cidr" {
  description = "CIDR block for VPC"
  type        = string
  default     = "10.0.0.0/16"
}

variable "public_subnet_cidr" {
  description = "CIDR block for public subnet"
  type        = string
  default     = "10.0.1.0/24"
}

variable "private_subnet_1_cidr" {
  description = "CIDR block for private subnet 1"
  type        = string
  default     = "10.0.2.0/24"
}

variable "private_subnet_2_cidr" {
  description = "CIDR block for private subnet 2"
  type        = string
  default     = "10.0.3.0/24"
}

# Database Configuration
variable "db_username" {
  description = "Database username"
  type        = string
  default     = "cloud-gis_admin"
}

variable "db_password" {
  description = "Database password"
  type        = string
  sensitive   = true
}

variable "db_name" {
  description = "Database name"
  type        = string
  default     = "cloud-gis_db"
}

# Security Configuration
variable "allowed_ip_ranges" {
  description = "IP ranges allowed for RDP access"
  type        = list(string)
  default     = ["0.0.0.0/0"]  # Change this to your IP for security
}

variable "domain_name" {
  description = "Domain name for the application"
  type        = string
  default     = "cloud-gis.local"
}
