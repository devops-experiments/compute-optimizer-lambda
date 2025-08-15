lambda_source      = "../lambda/cost.py"
lambda_source_type = "file"

lambda_role_iam_policy = [
  {
    sid       = "OrganizationPermission"
    effect    = "Allow"
    resources = ["*"]
    actions = [
      "organizations:*",
      "sts:AssumeRole"
  ] },
  {
    sid       = "S3ReadAccess"
    effect    = "Allow"
    resources = ["*"]
    actions = [
      "s3:Get*",
      "s3:List*",
      "s3:Describe*",
      "s3-object-lambda:Get*",
      "s3-object-lambda:List*"
  ] }
]


lambda_function_env_vars   = { LOG_LEVEL = "INFO", ACCOUNT = "162316071417" }
lambda_function_name       = "compute-optimizer-lmb"
description                = "compute-optimizer"
lambda_execution_role_name = "Compute-Optimizer-Lmb-Role"
tags = {
  "Tech.AppCode"    = "AWS",
  "Tech.Env.Number" = "1",
  "Tech.Env"        = "Prod",
  "map-migrated"    = "mig45219"

}
lambda_handler_name = "role.lambda_handler"
lambda_payload_name = "role.py"
lambda_memory_size  = 256
apply_vpc_config    = false

#Bucket
s3_bucket     = "computeoptimizer-report"
s3_versioning = { enabled = false, mfa_delete = false }


