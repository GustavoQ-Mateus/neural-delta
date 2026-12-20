mock_provider "aws" {
  mock_data "aws_iam_policy_document" {
    defaults = {
      json = "{\"Version\":\"2012-10-17\",\"Statement\":[]}"
    }
  }

  mock_resource "aws_instance" {
    override_during = plan

    defaults = {
      instance_initiated_shutdown_behavior = "provider-default"
    }
  }

  mock_data "aws_ec2_instance_type" {
    defaults = {
      default_cores = 64
    }
  }

  mock_data "aws_caller_identity" {
    defaults = {
      account_id = "111111111111"
      arn        = "arn:aws:sts::111111111111:assumed-role/neural-delta-operator/session"
    }
  }
}

variables {
  instance_type     = "c7a.16xlarge"
  availability_zone = "us-east-1a"
  geometry_dir      = "tests/fixtures/geometry"
  volume_size_gb    = 100
  jobs              = [{ mode = "CORNER_MODE", mesh = "standard" }]
}

run "spot_plan_does_not_send_the_shutdown_behavior" {
  command = plan

  variables {
    purchase_option = "spot"
  }

  assert {
    condition     = aws_instance.runner.instance_initiated_shutdown_behavior == "provider-default"
    error_message = "A spot instance must not send instance_initiated_shutdown_behavior, EC2 refuses to modify it."
  }

  assert {
    condition     = length(aws_instance.runner.instance_market_options) == 1
    error_message = "The spot plan must request a spot instance."
  }

  assert {
    condition     = length(aws_ec2_tag.spot_request) == 1 && aws_ec2_tag.spot_request[0].key == "project"
    error_message = "The spot request must carry the project tag, or the leftovers check cannot see it."
  }
}

run "on_demand_plan_sends_terminate" {
  command = plan

  variables {
    purchase_option = "on-demand"
  }

  assert {
    condition     = aws_instance.runner.instance_initiated_shutdown_behavior == "terminate"
    error_message = "The on demand reserve must terminate when the operating system shuts down."
  }

  assert {
    condition     = length(aws_instance.runner.instance_market_options) == 0
    error_message = "The on demand plan must not request a spot instance."
  }

  assert {
    condition     = length(aws_ec2_tag.spot_request) == 0
    error_message = "The on demand plan has no spot request to tag."
  }
}

run "root_is_refused" {
  command = plan

  override_data {
    target = data.aws_caller_identity.current
    values = {
      account_id = "111111111111"
      arn        = "arn:aws:iam::111111111111:root"
    }
  }

  expect_failures = [data.aws_caller_identity.current]
}

run "a_user_outside_the_operator_role_is_refused" {
  command = plan

  override_data {
    target = data.aws_caller_identity.current
    values = {
      account_id = "111111111111"
      arn        = "arn:aws:iam::111111111111:user/author"
    }
  }

  expect_failures = [data.aws_caller_identity.current]
}

run "runner_role_is_bounded" {
  command = plan

  assert {
    condition     = aws_iam_role.runner.permissions_boundary == "arn:aws:iam::111111111111:policy/neural-delta-cfd-runner-boundary"
    error_message = "The runner role must carry the boundary created by the bootstrap."
  }
}
