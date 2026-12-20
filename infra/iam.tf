data "aws_iam_policy_document" "assume" {
  statement {
    actions = ["sts:AssumeRole"]

    principals {
      type        = "Service"
      identifiers = ["ec2.amazonaws.com"]
    }
  }
}

data "aws_iam_policy_document" "runner" {
  statement {
    sid       = "ListTheProjectBucket"
    actions   = ["s3:ListBucket"]
    resources = [aws_s3_bucket.cfd.arn]
  }

  statement {
    sid     = "ReadSourceInputsAndProgress"
    actions = ["s3:GetObject"]
    resources = [
      for prefix in ["source", "inputs", "checkpoints", "results"] : "${aws_s3_bucket.cfd.arn}/${prefix}/*"
    ]
  }

  statement {
    sid     = "WriteProgressResultsAndLogs"
    actions = ["s3:PutObject", "s3:AbortMultipartUpload"]
    resources = [
      for prefix in ["checkpoints", "results", "logs"] : "${aws_s3_bucket.cfd.arn}/${prefix}/*"
    ]
  }

  statement {
    sid       = "DropReplacedCheckpoints"
    actions   = ["s3:DeleteObject"]
    resources = ["${aws_s3_bucket.cfd.arn}/checkpoints/*"]
  }
}

resource "aws_iam_role" "runner" {
  name                 = "${local.name}-runner"
  assume_role_policy   = data.aws_iam_policy_document.assume.json
  permissions_boundary = "arn:aws:iam::${data.aws_caller_identity.current.account_id}:policy/${local.name}-runner-boundary"
}

resource "aws_iam_role_policy" "runner" {
  name   = "project-bucket"
  role   = aws_iam_role.runner.id
  policy = data.aws_iam_policy_document.runner.json
}

resource "aws_iam_instance_profile" "runner" {
  name = "${local.name}-runner"
  role = aws_iam_role.runner.name
}
