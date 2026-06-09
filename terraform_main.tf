# ════════════════════════════════════════════════════════════════════════════════
#  Terraform Configuration for bkite
#  AWS Resources: EC2, S3, Secrets Manager, IAM, VPC
# ════════════════════════════════════════════════════════════════════════════════

terraform {
  required_version = ">= 1.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
  # Uncomment after first apply to store state in S3
  # backend "s3" {
  #   bucket         = "bkite-terraform-state"
  #   key            = "prod/terraform.tfstate"
  #   region         = "us-east-1"
  #   encrypt        = true
  #   dynamodb_table = "terraform-locks"
  # }
}

provider "aws" {
  region = var.aws_region

  default_tags {
    tags = {
      Environment = var.environment
      Project     = "bkite"
      ManagedBy   = "terraform"
      CreatedAt   = timestamp()
    }
  }
}

# ════════════════════════════════════════════════════════════════════════════════
#  VARIABLES
# ════════════════════════════════════════════════════════════════════════════════

variable "aws_region" {
  default = "us-east-1"
}

variable "environment" {
  default = "prod"
}

variable "ec2_instance_type" {
  default = "t3.micro"  # Free tier eligible
}

variable "kite_api_key" {
  description = "Kite Connect API Key"
  sensitive   = true
}

variable "kite_access_token" {
  description = "Kite Connect Access Token"
  sensitive   = true
}

variable "github_token" {
  description = "GitHub personal access token for deployment"
  sensitive   = true
}

# ════════════════════════════════════════════════════════════════════════════════
#  VPC & SECURITY
# ════════════════════════════════════════════════════════════════════════════════

resource "aws_vpc" "bkite" {
  cidr_block           = "10.0.0.0/16"
  enable_dns_hostnames = true
  enable_dns_support   = true

  tags = {
    Name = "bkite-vpc"
  }
}

resource "aws_subnet" "bkite_public" {
  vpc_id                  = aws_vpc.bkite.id
  cidr_block              = "10.0.1.0/24"
  availability_zone       = data.aws_availability_zones.available.names[0]
  map_public_ip_on_launch = true

  tags = {
    Name = "bkite-public-subnet"
  }
}

resource "aws_internet_gateway" "bkite" {
  vpc_id = aws_vpc.bkite.id

  tags = {
    Name = "bkite-igw"
  }
}

resource "aws_route_table" "bkite_public" {
  vpc_id = aws_vpc.bkite.id

  route {
    cidr_block      = "0.0.0.0/0"
    gateway_id      = aws_internet_gateway.bkite.id
  }

  tags = {
    Name = "bkite-public-rt"
  }
}

resource "aws_route_table_association" "bkite_public" {
  subnet_id      = aws_subnet.bkite_public.id
  route_table_id = aws_route_table.bkite_public.id
}

resource "aws_security_group" "bkite" {
  name        = "bkite-sg"
  description = "Security group for bkite EC2"
  vpc_id      = aws_vpc.bkite.id

  # SSH from anywhere (restrict to your IP in production!)
  ingress {
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]  # CHANGE THIS TO YOUR IP
  }

  # Flask API (5000)
  ingress {
    from_port   = 5000
    to_port     = 5000
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  # HTTPS (443)
  ingress {
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  # Allow all outbound
  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = {
    Name = "bkite-sg"
  }
}

# ════════════════════════════════════════════════════════════════════════════════
#  IAM ROLE FOR EC2
# ════════════════════════════════════════════════════════════════════════════════

resource "aws_iam_role" "bkite_ec2" {
  name = "bkite-ec2-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Action = "sts:AssumeRole"
      Effect = "Allow"
      Principal = {
        Service = "ec2.amazonaws.com"
      }
    }]
  })
}

resource "aws_iam_role_policy" "bkite_ec2" {
  name = "bkite-ec2-policy"
  role = aws_iam_role.bkite_ec2.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "s3:GetObject",
          "s3:PutObject",
          "s3:ListBucket"
        ]
        Resource = [
          aws_s3_bucket.bkite_data.arn,
          "${aws_s3_bucket.bkite_data.arn}/*"
        ]
      },
      {
        Effect = "Allow"
        Action = [
          "secretsmanager:GetSecretValue"
        ]
        Resource = "arn:aws:secretsmanager:${var.aws_region}:*:secret:bkite/*"
      },
      {
        Effect = "Allow"
        Action = [
          "logs:CreateLogGroup",
          "logs:CreateLogStream",
          "logs:PutLogEvents"
        ]
        Resource = "arn:aws:logs:${var.aws_region}:*:*"
      },
      {
        Effect = "Allow"
        Action = [
          "ecr:GetAuthorizationToken",
          "ecr:GetDownloadUrlForLayer",
          "ecr:BatchGetImage",
          "ecr:BatchCheckLayerAvailability"
        ]
        Resource = "*"
      }
    ]
  })
}

resource "aws_iam_instance_profile" "bkite_ec2" {
  name = "bkite-ec2-profile"
  role = aws_iam_role.bkite_ec2.name
}

# ════════════════════════════════════════════════════════════════════════════════
#  EC2 INSTANCE
# ════════════════════════════════════════════════════════════════════════════════

data "aws_availability_zones" "available" {
  state = "available"
}

data "aws_ami" "ubuntu" {
  most_recent = true
  owners      = ["099720109477"]  # Canonical

  filter {
    name   = "name"
    values = ["ubuntu/images/hvm-ssd/ubuntu-jammy-22.04-amd64-server-*"]
  }

  filter {
    name   = "virtualization-type"
    values = ["hvm"]
  }
}

resource "aws_instance" "bkite" {
  ami                    = data.aws_ami.ubuntu.id
  instance_type          = var.ec2_instance_type
  subnet_id              = aws_subnet.bkite_public.id
  vpc_security_group_ids = [aws_security_group.bkite.id]
  iam_instance_profile   = aws_iam_instance_profile.bkite_ec2.name

  # Root volume
  root_block_device {
    volume_size           = 30
    volume_type           = "gp3"
    delete_on_termination = true
  }

  # User data script to install Docker and deploy
  user_data = base64encode(templatefile("${path.module}/user_data.sh", {
    aws_region       = var.aws_region
    github_token     = var.github_token
  }))

  tags = {
    Name = "bkite-algo-server"
  }

  depends_on = [aws_internet_gateway.bkite]
}

resource "aws_eip" "bkite" {
  instance = aws_instance.bkite.id
  domain   = "vpc"

  tags = {
    Name = "bkite-eip"
  }

  depends_on = [aws_internet_gateway.bkite]
}

# ════════════════════════════════════════════════════════════════════════════════
#  S3 BUCKET
# ════════════════════════════════════════════════════════════════════════════════

resource "aws_s3_bucket" "bkite_data" {
  bucket = "bkite-data-${data.aws_caller_identity.current.account_id}"

  tags = {
    Name = "bkite-data-bucket"
  }
}

resource "aws_s3_bucket_versioning" "bkite_data" {
  bucket = aws_s3_bucket.bkite_data.id

  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_lifecycle_configuration" "bkite_data" {
  bucket = aws_s3_bucket.bkite_data.id

  rule {
    id     = "archive-old-logs"
    status = "Enabled"

    # Archive to Glacier after 90 days
    transition {
      days          = 90
      storage_class = "GLACIER"
    }

    # Delete after 365 days
    expiration {
      days = 365
    }
  }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "bkite_data" {
  bucket = aws_s3_bucket.bkite_data.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

# ════════════════════════════════════════════════════════════════════════════════
#  SECRETS MANAGER
# ════════════════════════════════════════════════════════════════════════════════

resource "aws_secretsmanager_secret" "bkite_kite" {
  name                    = "bkite/kite-credentials"
  recovery_window_in_days = 7

  tags = {
    Name = "bkite-kite-creds"
  }
}

resource "aws_secretsmanager_secret_version" "bkite_kite" {
  secret_id = aws_secretsmanager_secret.bkite_kite.id

  secret_string = jsonencode({
    api_key        = var.kite_api_key
    access_token   = var.kite_access_token
  })
}

# ════════════════════════════════════════════════════════════════════════════════
#  CloudWatch Log Group
# ════════════════════════════════════════════════════════════════════════════════

resource "aws_cloudwatch_log_group" "bkite" {
  name              = "/bkite/algo-runs"
  retention_in_days = 30

  tags = {
    Name = "bkite-logs"
  }
}

# ════════════════════════════════════════════════════════════════════════════════
#  ECR Repository
# ════════════════════════════════════════════════════════════════════════════════

resource "aws_ecr_repository" "bkite" {
  name                 = "bkite-algo"
  image_tag_mutability = "MUTABLE"

  image_scanning_configuration {
    scan_on_push = true
  }

  tags = {
    Name = "bkite-algo-repo"
  }
}

resource "aws_ecr_lifecycle_policy" "bkite" {
  repository = aws_ecr_repository.bkite.name

  policy = jsonencode({
    rules = [
      {
        rulePriority = 1
        description  = "Keep last 5 images"
        selection = {
          tagStatus     = "tagged"
          tagPrefixList = ["latest"]
          countType     = "imageCountMoreThan"
          countNumber   = 5
        }
        action = {
          type = "expire"
        }
      }
    ]
  })
}

# ════════════════════════════════════════════════════════════════════════════════
#  DATA SOURCES
# ════════════════════════════════════════════════════════════════════════════════

data "aws_caller_identity" "current" {}

# ════════════════════════════════════════════════════════════════════════════════
#  OUTPUTS
# ════════════════════════════════════════════════════════════════════════════════

output "ec2_public_ip" {
  value       = aws_eip.bkite.public_ip
  description = "Public IP of bkite EC2 instance"
}

output "ec2_instance_id" {
  value       = aws_instance.bkite.id
  description = "EC2 Instance ID"
}

output "s3_bucket_name" {
  value       = aws_s3_bucket.bkite_data.id
  description = "S3 bucket for data storage"
}

output "ecr_repository_url" {
  value       = aws_ecr_repository.bkite.repository_url
  description = "ECR repository URL for Docker images"
}

output "security_group_id" {
  value       = aws_security_group.bkite.id
  description = "Security group ID"
}

output "iam_role_arn" {
  value       = aws_iam_role.bkite_ec2.arn
  description = "IAM role ARN for EC2"
}
