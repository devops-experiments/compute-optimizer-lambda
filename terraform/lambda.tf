locals {
  env = {
    S3_BUCKET = module.roles_bucket.s3_bucket_id
  }
  lambda_timeout = 900
}

module "lambda_function" {
  source                           = "git::ssh://git@bitbucket.us.comerica.net:7999/aws2/tf-lambda?ref=v1.1.0"
  lambda_function_name             = var.lambda_function_name
  lambda_function_env_vars         = merge(var.lambda_function_env_vars, local.env)
  lambda_handler_name              = var.lambda_handler_name
  lambda_execution_role_iam_policy = var.lambda_role_iam_policy
  lambda_runtime                   = var.lambda_runtime
  lambda_sg_egress_rules           = var.lambda_sg_egress_rules
  lambda_sg_ingress_rules          = var.lambda_sg_ingress_rules
  lambda_source_location           = var.lambda_source_location
  lambda_source_type               = var.lambda_source_type
  publish_new_version              = var.publish_new_version
  tags                             = var.tags
  lambda_execution_role_name       = var.lambda_execution_role_name
  apply_vpc_config                 = var.apply_vpc_config
  lambda_timeout                   = local.lambda_timeout
  lambda_memory_size               = var.lambda_memory_size
}
