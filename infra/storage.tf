data "aws_caller_identity" "current" {
  lifecycle {
    postcondition {
      condition     = !endswith(self.arn, ":root") && strcontains(self.arn, ":assumed-role/${local.operator_role}/")
      error_message = "Run this stack only with the ${local.operator_role} role, through the project profile. Never with root."
    }
  }
}

locals {
  case_root = "${path.module}/../cfd"
  source_files = setunion(
    ["Dockerfile", ".dockerignore"],
    fileset(local.case_root, "case/**"),
    fileset(local.case_root, "nd_cfd/*.py"),
  )
  geometry    = jsondecode(file("${var.geometry_dir}/geometry.json"))
  input_files = toset(concat(["geometry.json"], [for mode in values(local.geometry.modes) : mode.stl.path]))
}

resource "aws_s3_bucket" "cfd" {
  bucket        = "${local.name}-${data.aws_caller_identity.current.account_id}"
  force_destroy = true
}

resource "aws_s3_bucket_public_access_block" "cfd" {
  bucket                  = aws_s3_bucket.cfd.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_versioning" "cfd" {
  bucket = aws_s3_bucket.cfd.id

  versioning_configuration {
    status = "Enabled"
  }
}

# SSE-S3 on purpose: a customer managed key costs money every month and outlives the destroy.
#trivy:ignore:AWS-0132
resource "aws_s3_bucket_server_side_encryption_configuration" "cfd" {
  bucket = aws_s3_bucket.cfd.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

resource "aws_s3_bucket_lifecycle_configuration" "cfd" {
  bucket     = aws_s3_bucket.cfd.id
  depends_on = [aws_s3_bucket_versioning.cfd]

  rule {
    id     = "drop-replaced-checkpoints"
    status = "Enabled"

    filter {
      prefix = "checkpoints/"
    }

    noncurrent_version_expiration {
      noncurrent_days = 1
    }

    abort_incomplete_multipart_upload {
      days_after_initiation = 1
    }
  }
}

data "aws_iam_policy_document" "bucket" {
  statement {
    sid       = "DenyPlainHttp"
    effect    = "Deny"
    actions   = ["s3:*"]
    resources = [aws_s3_bucket.cfd.arn, "${aws_s3_bucket.cfd.arn}/*"]

    principals {
      type        = "*"
      identifiers = ["*"]
    }

    condition {
      test     = "Bool"
      variable = "aws:SecureTransport"
      values   = ["false"]
    }
  }
}

resource "aws_s3_bucket_policy" "cfd" {
  bucket     = aws_s3_bucket.cfd.id
  policy     = data.aws_iam_policy_document.bucket.json
  depends_on = [aws_s3_bucket_public_access_block.cfd]
}

resource "aws_s3_object" "source" {
  for_each = local.source_files

  bucket      = aws_s3_bucket.cfd.id
  key         = "source/${each.value}"
  source      = "${local.case_root}/${each.value}"
  source_hash = filemd5("${local.case_root}/${each.value}")
}

resource "aws_s3_object" "input" {
  for_each = local.input_files

  bucket      = aws_s3_bucket.cfd.id
  key         = "inputs/${each.value}"
  source      = "${var.geometry_dir}/${each.value}"
  source_hash = filemd5("${var.geometry_dir}/${each.value}")
}
