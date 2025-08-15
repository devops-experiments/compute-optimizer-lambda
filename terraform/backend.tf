terraform {
  backend "s3" {
    encrypt = true
    region  = "us-east-1"
    key     = "computeoptimizerlambda"
  }

}
provider "aws" {
  region = "us-east-1"
}
