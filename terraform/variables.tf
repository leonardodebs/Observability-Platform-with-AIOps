variable "aws_region" {
  description = "AWS region for resources"
  type        = string
  default     = "us-east-1"
}

variable "vpc_cidr" {
  description = "CIDR block for VPC"
  type        = string
  default     = "10.0.0.0/16"
}

variable "private_subnet_1" {
  description = "Private subnet 1 CIDR"
  type        = string
  default     = "10.0.1.0/24"
}

variable "private_subnet_2" {
  description = "Private subnet 2 CIDR"
  type        = string
  default     = "10.0.2.0/24"
}

variable "public_subnet_1" {
  description = "Public subnet 1 CIDR"
  type        = string
  default     = "10.0.101.0/24"
}

variable "public_subnet_2" {
  description = "Public subnet 2 CIDR"
  type        = string
  default     = "10.0.102.0/24"
}

variable "db_instance_class" {
  description = "RDS instance class"
  type        = string
  default     = "db.t3.micro"
}

variable "redis_node_type" {
  description = "ElastiCache node type"
  type        = string
  default     = "cache.t3.micro"
}

variable "environment" {
  description = "Environment name"
  type        = string
  default     = "production"
}

variable "ecr_registry" {
  description = "ECR registry URL"
  type        = string
  default     = "123456789012.dkr.ecr.us-east-1.amazonaws.com"
}

variable "image_tag" {
  description = "Docker image tag"
  type        = string
  default     = "latest"
}

variable "certificate_domain" {
  description = "Domain for ACM certificate"
  type        = string
  default     = "observeiq.example.com"
}