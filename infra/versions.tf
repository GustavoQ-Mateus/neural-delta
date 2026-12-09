terraform {
  required_version = ">= 1.17.0, < 2.0.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "6.75.0"
    }
  }

  backend "s3" {
    key          = "cfd/terraform.tfstate"
    region       = "us-east-1"
    encrypt      = true
    use_lockfile = true
  }
}

provider "aws" {
  region = local.region

  default_tags {
    tags = local.tags
  }
}

locals {
  region        = "us-east-1"
  instance_type = "c7a.8xlarge"
  cores         = 32
  name          = "neural-delta-cfd"
  tags          = { project = "neural-delta" }
}
