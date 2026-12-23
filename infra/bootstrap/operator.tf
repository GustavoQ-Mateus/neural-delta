locals {
  project          = "neural-delta"
  region           = "us-east-1"
  account          = data.aws_caller_identity.current.account_id
  ec2_arn          = "arn:aws:ec2:${local.region}:${local.account}"
  iam_arn          = "arn:aws:iam::${local.account}"
  run_bucket_arn   = "arn:aws:s3:::${local.project}-cfd-${local.account}"
  runner_name      = "${local.project}-cfd-runner"
  runner_role_arn  = "${local.iam_arn}:role/${local.runner_name}"
  runner_boundary  = "${local.runner_name}-boundary"
  instance_family  = "c7a.*"
  state_key_prefix = "cfd/"
}

data "aws_iam_policy_document" "runner_boundary" {
  statement {
    sid       = "ListTheRunBucket"
    actions   = ["s3:ListBucket"]
    resources = [local.run_bucket_arn]
  }

  statement {
    sid       = "UseRunObjects"
    actions   = ["s3:GetObject", "s3:PutObject", "s3:AbortMultipartUpload", "s3:DeleteObject"]
    resources = ["${local.run_bucket_arn}/*"]
  }
}

resource "aws_iam_policy" "runner_boundary" {
  name        = local.runner_boundary
  description = "Most the CFD instance role can ever do, so that the operator cannot grow it"
  policy      = data.aws_iam_policy_document.runner_boundary.json
}

data "aws_iam_policy_document" "operator_trust" {
  statement {
    actions = ["sts:AssumeRole"]

    principals {
      type        = "AWS"
      identifiers = [data.aws_caller_identity.current.arn]
    }
  }
}

resource "aws_iam_role" "operator" {
  name               = "${local.project}-operator"
  description        = "Runs the CFD stack and the nd_cloud command line"
  assume_role_policy = data.aws_iam_policy_document.operator_trust.json

  lifecycle {
    precondition {
      condition     = strcontains(data.aws_caller_identity.current.arn, ":user/")
      error_message = "Apply the bootstrap with the author's IAM user, which becomes the only principal that can assume the operator role. Never with root."
    }
  }
}

resource "aws_iam_role_policy" "operator_reads" {
  name   = "reads"
  role   = aws_iam_role.operator.id
  policy = data.aws_iam_policy_document.operator_reads.json
}

resource "aws_iam_role_policy" "operator_storage" {
  name   = "state-and-run-bucket"
  role   = aws_iam_role.operator.id
  policy = data.aws_iam_policy_document.operator_storage.json
}

resource "aws_iam_role_policy" "operator_runner_identity" {
  name   = "runner-role"
  role   = aws_iam_role.operator.id
  policy = data.aws_iam_policy_document.operator_runner_identity.json
}

resource "aws_iam_role_policy" "operator_compute" {
  name   = "runner-instance"
  role   = aws_iam_role.operator.id
  policy = data.aws_iam_policy_document.operator_compute.json
}

data "aws_iam_policy_document" "operator_reads" {
  statement {
    sid = "PricesQuotasAndLeftovers"

    actions = [
      "ec2:Describe*",
      "pricing:GetProducts",
      "servicequotas:GetServiceQuota",
      "servicequotas:ListRequestedServiceQuotaChangeHistory",
      "tag:GetResources",
      "iam:ListRoles",
      "iam:ListInstanceProfiles",
      "s3:ListAllMyBuckets",
    ]

    resources = ["*"]
  }

  statement {
    sid       = "SeeTheBudget"
    actions   = ["budgets:ViewBudget"]
    resources = ["arn:aws:budgets::${local.account}:budget/${aws_budgets_budget.monthly.name}"]
  }
}

data "aws_iam_policy_document" "operator_storage" {
  statement {
    sid       = "ListState"
    actions   = ["s3:ListBucket"]
    resources = [aws_s3_bucket.state.arn]
  }

  statement {
    sid       = "UseCfdState"
    actions   = ["s3:GetObject", "s3:PutObject", "s3:DeleteObject"]
    resources = ["${aws_s3_bucket.state.arn}/${local.state_key_prefix}*"]
  }

  statement {
    sid       = "ManageRunBucket"
    actions   = ["s3:*"]
    resources = [local.run_bucket_arn, "${local.run_bucket_arn}/*"]
  }
}

data "aws_iam_policy_document" "operator_runner_identity" {
  statement {
    sid       = "CreateRunnerRoleOnlyInsideTheBoundary"
    actions   = ["iam:CreateRole", "iam:PutRolePolicy"]
    resources = [local.runner_role_arn]

    condition {
      test     = "ArnEquals"
      variable = "iam:PermissionsBoundary"
      values   = [aws_iam_policy.runner_boundary.arn]
    }
  }

  statement {
    sid = "ManageRunnerRole"

    actions = [
      "iam:GetRole",
      "iam:DeleteRole",
      "iam:TagRole",
      "iam:UntagRole",
      "iam:GetRolePolicy",
      "iam:DeleteRolePolicy",
      "iam:ListRolePolicies",
      "iam:ListAttachedRolePolicies",
      "iam:ListInstanceProfilesForRole",
    ]

    resources = [local.runner_role_arn]
  }

  statement {
    sid = "ManageRunnerInstanceProfile"

    actions = [
      "iam:CreateInstanceProfile",
      "iam:DeleteInstanceProfile",
      "iam:GetInstanceProfile",
      "iam:TagInstanceProfile",
      "iam:UntagInstanceProfile",
      "iam:AddRoleToInstanceProfile",
      "iam:RemoveRoleFromInstanceProfile",
    ]

    resources = ["${local.iam_arn}:instance-profile/${local.runner_name}"]
  }

  statement {
    sid       = "PassRunnerRoleOnlyToEc2"
    actions   = ["iam:PassRole"]
    resources = [local.runner_role_arn]

    condition {
      test     = "StringEquals"
      variable = "iam:PassedToService"
      values   = ["ec2.amazonaws.com"]
    }
  }
}

data "aws_iam_policy_document" "operator_compute" {
  statement {
    sid       = "LaunchOnlyTaggedC7a"
    actions   = ["ec2:RunInstances"]
    resources = ["${local.ec2_arn}:instance/*"]

    condition {
      test     = "StringEquals"
      variable = "aws:RequestTag/project"
      values   = [local.project]
    }

    condition {
      test     = "StringLike"
      variable = "ec2:InstanceType"
      values   = [local.instance_family]
    }
  }

  statement {
    sid     = "LaunchSupportingResources"
    actions = ["ec2:RunInstances"]

    resources = [
      "${local.ec2_arn}:volume/*",
      "${local.ec2_arn}:network-interface/*",
      "${local.ec2_arn}:subnet/*",
      "${local.ec2_arn}:security-group/*",
      "${local.ec2_arn}:spot-instances-request/*",
      "arn:aws:ec2:${local.region}::image/*",
      "arn:aws:ec2:${local.region}::snapshot/*",
    ]
  }

  statement {
    sid       = "CreateTaggedSecurityGroup"
    actions   = ["ec2:CreateSecurityGroup"]
    resources = ["${local.ec2_arn}:security-group/*"]

    condition {
      test     = "StringEquals"
      variable = "aws:RequestTag/project"
      values   = [local.project]
    }
  }

  statement {
    sid       = "CreateSecurityGroupInVpc"
    actions   = ["ec2:CreateSecurityGroup"]
    resources = ["${local.ec2_arn}:vpc/*"]
  }

  statement {
    sid       = "TagWhileCreating"
    actions   = ["ec2:CreateTags"]
    resources = ["${local.ec2_arn}:*/*"]

    condition {
      test     = "StringEquals"
      variable = "ec2:CreateAction"
      values   = ["RunInstances", "CreateSecurityGroup"]
    }
  }

  # The provider does not tag the spot request, so the project tag is added after it exists.
  statement {
    sid       = "TagSpotRequestWithTheProjectOnly"
    actions   = ["ec2:CreateTags"]
    resources = ["${local.ec2_arn}:spot-instances-request/*"]

    condition {
      test     = "StringEquals"
      variable = "aws:RequestTag/project"
      values   = [local.project]
    }

    condition {
      test     = "ForAllValues:StringEquals"
      variable = "aws:TagKeys"
      values   = ["project"]
    }
  }

  statement {
    sid = "ChangeOnlyProjectResources"

    actions = [
      "ec2:TerminateInstances",
      "ec2:ModifyInstanceAttribute",
      "ec2:CancelSpotInstanceRequests",
      "ec2:CreateTags",
      "ec2:DeleteTags",
      "ec2:DeleteSecurityGroup",
      "ec2:AuthorizeSecurityGroupEgress",
      "ec2:RevokeSecurityGroupEgress",
    ]

    resources = ["${local.ec2_arn}:*/*"]

    condition {
      test     = "StringEquals"
      variable = "aws:ResourceTag/project"
      values   = [local.project]
    }
  }

  statement {
    sid       = "EgressRulesOfTheProjectGroup"
    actions   = ["ec2:AuthorizeSecurityGroupEgress", "ec2:RevokeSecurityGroupEgress"]
    resources = ["${local.ec2_arn}:security-group-rule/*"]
  }
}

output "operator_role_arn" {
  value = aws_iam_role.operator.arn
}
