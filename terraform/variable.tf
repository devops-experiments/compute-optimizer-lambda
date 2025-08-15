variable "cloudwatch_log_retention" {
  description = "Number of days to retrain logs in Cloudwatch"
  type        = number
  default     = 30
}

variable "lambda_aliases" {
  description = "List of Aliases to use with this function."
  type = list(object({
    alias                      = optional(string)
    name                       = optional(string)
    description                = optional(string)
    function_version           = optional(string)
    additional_version_weights = optional(map(any))
  }))
  default = []

}

variable "lambda_destination" {
  description = "The AWS Resource this lambda function should send result"
  type = object({
    success_arn = optional(string)
    failure_arn = optional(string)
    alias       = optional(string)
  })
  default = null

}

variable "lambda_dlq" {
  description = "ARN for the Dead Letter Queue"
  type        = string
  default     = null
}

variable "lambda_function_env_vars" {
  description = "A map of environment variables for the lambda function"
  type        = map(any)
}

variable "lambda_function_name" {
  description = "Name for the lambda function"
  type        = string
}

variable "description" {
  description = "Short description for the lambda function"
  type        = string
}
variable "lambda_handler_name" {
  description = ""
  type        = string
}

variable "lambda_role_iam_policy" {
  description = "Statements for the IAM policy that will be assigned to the lambda role"
  type = object({
    policy_id = optional(string, null)
    version   = optional(string, null)
    statements = list(object({
      sid           = optional(string, null)
      effect        = optional(string, null)
      actions       = optional(list(string), null)
      not_actions   = optional(list(string), null)
      resources     = optional(list(string), null)
      not_resources = optional(list(string), null)
      conditions = optional(list(object({
        test     = string
        variable = string
        values   = list(string)
      })), [])
      principals = optional(list(object({
        type        = string
        identifiers = list(string)
      })), [])
      not_principals = optional(list(object({
        type        = string
        identifiers = list(string)
      })), [])
    }))
  })
  default = null
}

variable "lambda_execution_role_name" {
  description = "Name for the lambda role"
  type        = string
}

variable "lambda_runtime" {
  description = "Runtime to use for this function"
  type        = string
  default     = "python3.12"
}

variable "lambda_sg_egress_rules" {
  type = list(object({
    from_port   = number
    to_port     = number
    protocol    = string
    cidr_block  = string
    description = string
  }))
  default = []
}

variable "lambda_sg_ingress_rules" {
  type = list(object({
    from_port   = number
    to_port     = number
    protocol    = string
    cidr_block  = string
    description = string
  }))
  default = []
}

variable "lambda_source" {
  description = "Path to location that contains the lambda code"
  type        = string
}

variable "lambda_source_type" {
  description = "Is lambada_source a file or a directory?"
  type        = string
  validation {
    condition     = var.lambda_source_type == "file" || var.lambda_source_type == "directory"
    error_message = "Valid values for lambda_source_type are file or directory. "
  }
}

variable "lambda_triggers" {
  description = "ARN of the S3 bucket that should trigger execution of this lambda function."
  type = list(object({
    id             = string
    function_alias = optional(string)
    source_arn     = string
    options = object({
      batch_size                         = optional(number, 10)
      maximum_batching_window_in_seconds = optional(number, 0)
      scaling_config                     = optional(number, 10)
      filter                             = optional(list(map(any)))
    })

  }))
  default = []
}

variable "lambda_payload_name" {
  description = "Name of the zip file to be created"
  type        = string
}

variable "publish_new_version" {
  description = "Whether or not we should publish a new lambda version"
  type        = bool
  default     = false

}

# variable "region" {
#   description = "Deployment region"
#   type        = string
# }

variable "tags" {
  description = "A map of tag names and values (will be validated by tf-tag-validation module, so must include required tags)"
  type        = map(any)
}

variable "s3_bucket" {
  description = "Bucket Name"
  type        = string
}

variable "s3_versioning" {
  description = "Map containing versioning configuration."
  type        = map(string)
}

variable "service_rules" {
  type    = map(any)
  default = {}
}

variable "apply_vpc_config" {
  description = "Whether to attach vpc config to lambda. False only for organization master payer account lambda's. "
  type        = bool
  default     = true
}

variable "lambda_memory_size" {
  description = "The amount of memory in MB your lambda is allowed to use at runtime."
  type        = string
  default     = "128"
}
