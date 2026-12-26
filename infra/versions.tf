terraform {
  required_version = ">= 1.11"

  required_providers {
    aws     = { source = "hashicorp/aws", version = "~> 6.0" }
    archive = { source = "hashicorp/archive", version = "~> 2.7" }
  }

  # El bucket y la ruta los pasa tf.sh: el estado nunca queda en una computadora (D59).
  backend "s3" {
    region       = "us-east-1"
    encrypt      = true
    use_lockfile = true
  }
}

provider "aws" {
  region = "us-east-1"
  default_tags {
    tags = { Project = "glambot", Env = var.env }
  }
}

data "aws_caller_identity" "current" {}
data "aws_region" "current" {}

locals {
  name    = "glambot-${var.env}"
  account = data.aws_caller_identity.current.account_id
  region  = data.aws_region.current.region
}
