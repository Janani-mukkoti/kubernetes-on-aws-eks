# AWS provider configuration. Region is parameterized (defaults to us-east-1).
# Credentials are sourced from the standard AWS provider chain (env vars,
# shared config/credentials file, or an assumed role) -- never hardcoded.
provider "aws" {
  region = var.aws_region

  # Apply a consistent set of tags to every taggable resource.
  default_tags {
    tags = local.common_tags
  }
}
