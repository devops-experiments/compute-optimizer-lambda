module "lambda" {
  source                          = "git::ssh://git@bitbucket.us.comerica.net:7999/aws2/tf-lambda.git?ref=v2.0.0" # Check CHANGELOG.md for version number
  aliases                         = var.lambda_aliases
  destination                     = var.lambda_destination
  env_vars                        = var.lambda_function_env_vars
  handler_name                    = var.lambda_handler_name
  additional_exec_role_statements = var.lambda_role_iam_policy
  runtime                         = var.lambda_runtime
  source_location                 = var.lambda_source
  is_local_source                 = true
  publish_new_version             = var.publish_new_version
  tags                            = var.tags
  description                     = var.description

}
