data "aws_ami" "al2023" {
  owners      = ["amazon"]
  most_recent = true

  filter {
    name   = "name"
    values = ["al2023-ami-${var.ami_release}.*-kernel-6.12-x86_64"]
  }
}

data "aws_vpc" "default" {
  default = true
}

data "aws_subnet" "selected" {
  vpc_id            = data.aws_vpc.default.id
  availability_zone = var.availability_zone
  default_for_az    = true
}

resource "aws_security_group" "runner" {
  name        = "${local.name}-runner"
  description = "No inbound traffic. Outbound web only, for packages, the container image and AWS APIs."
  vpc_id      = data.aws_vpc.default.id

  # Outbound web is needed for Docker Hub, the package mirrors and S3. There is no inbound rule.
  #trivy:ignore:AWS-0104
  egress {
    description = "HTTPS"
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  # The Ubuntu package mirrors of the base image are plain HTTP, with signed packages.
  #trivy:ignore:AWS-0104
  egress {
    description = "HTTP for package mirrors"
    from_port   = 80
    to_port     = 80
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

data "aws_ec2_instance_type" "runner" {
  instance_type = var.instance_type
}

locals {
  cores                = data.aws_ec2_instance_type.runner.default_cores
  final_upload_minutes = 15
  # A result or checkpoint made by other case files must never be reused, so any change in them changes this key.
  case_configuration = sha256(jsonencode({ for file in local.source_files : file => filemd5("${local.case_root}/${file}") }))
  # EC2 refuses to modify this attribute on a spot instance, so only the on demand reserve sends it.
  shutdown_behavior = var.purchase_option == "spot" ? null : "terminate"
}

resource "aws_instance" "runner" {
  ami                                  = data.aws_ami.al2023.id
  instance_type                        = var.instance_type
  subnet_id                            = data.aws_subnet.selected.id
  vpc_security_group_ids               = [aws_security_group.runner.id]
  associate_public_ip_address          = true
  iam_instance_profile                 = aws_iam_instance_profile.runner.name
  instance_initiated_shutdown_behavior = local.shutdown_behavior
  user_data_replace_on_change          = true
  volume_tags                          = local.tags

  user_data = templatefile("${path.module}/templates/run-jobs.sh.tftpl", {
    bucket               = aws_s3_bucket.cfd.id
    region               = local.region
    geometry_version     = local.geometry.geometry_version
    jobs                 = join(" ", [for job in var.jobs : "${job.mode}/${job.mesh}"])
    git_commit           = var.git_commit
    cores                = local.cores
    checkpoint_seconds   = var.checkpoint_seconds
    max_runtime_minutes  = var.max_runtime_hours * 60
    final_upload_minutes = local.final_upload_minutes
    case_configuration   = local.case_configuration
  })

  dynamic "instance_market_options" {
    for_each = var.purchase_option == "spot" ? [var.purchase_option] : []

    content {
      market_type = "spot"

      spot_options {
        spot_instance_type             = "one-time"
        instance_interruption_behavior = "terminate"
      }
    }
  }

  metadata_options {
    http_endpoint               = "enabled"
    http_tokens                 = "required"
    http_put_response_hop_limit = 1
  }

  root_block_device {
    encrypted             = true
    volume_type           = "gp3"
    volume_size           = var.volume_size_gb
    delete_on_termination = true
  }

  tags = { Name = "${local.name}-runner" }

  depends_on = [aws_s3_object.source, aws_s3_object.input, aws_iam_role_policy.runner]
}

# The provider does not tag the spot request it creates, and the leftovers check finds project requests by tag.
resource "aws_ec2_tag" "spot_request" {
  count = var.purchase_option == "spot" ? 1 : 0

  resource_id = aws_instance.runner.spot_instance_request_id
  key         = "project"
  value       = local.tags.project
}

output "bucket" {
  value = aws_s3_bucket.cfd.id
}

output "instance_id" {
  value = aws_instance.runner.id
}

output "case_configuration" {
  value = local.case_configuration
}

output "geometry_version" {
  value = local.geometry.geometry_version
}

output "ami_name" {
  value = data.aws_ami.al2023.name
}
