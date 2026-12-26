resource "aws_ecr_repository" "render" {
  name                 = "${local.name}-render"
  image_tag_mutability = "IMMUTABLE"
}

resource "aws_ecr_lifecycle_policy" "render" {
  repository = aws_ecr_repository.render.name
  policy = jsonencode({ rules = [{
    rulePriority = 1
    selection    = { tagStatus = "any", countType = "imageCountMoreThan", countNumber = 2 }
    action       = { type = "expire" }
  }] })
}

locals {
  render = var.render_image_tag == "" ? toset([]) : toset(["render"])
}

data "aws_iam_policy_document" "lambda_assume" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["lambda.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "render" {
  name               = "${local.name}-render"
  assume_role_policy = data.aws_iam_policy_document.lambda_assume.json
}

data "aws_iam_policy_document" "render" {
  statement {
    actions   = ["s3:GetObject"]
    resources = ["${aws_s3_bucket.videos["raw"].arn}/raw/*"]
  }
  statement {
    actions   = ["s3:PutObject"]
    resources = ["${aws_s3_bucket.videos["final"].arn}/final/*"]
  }
  statement {
    actions   = ["logs:CreateLogStream", "logs:PutLogEvents"]
    resources = ["${aws_cloudwatch_log_group.render.arn}:*"]
  }
  statement {
    actions   = ["sns:Publish"]
    resources = [aws_sns_topic.alerts.arn]
  }
}

resource "aws_iam_role_policy" "render" {
  role   = aws_iam_role.render.id
  policy = data.aws_iam_policy_document.render.json
}

resource "aws_cloudwatch_log_group" "render" {
  name              = "/aws/lambda/${local.name}-render"
  retention_in_days = var.log_retention_days
}

resource "aws_lambda_function" "render" {
  for_each      = local.render
  function_name = "${local.name}-render"
  role          = aws_iam_role.render.arn
  package_type  = "Image"
  image_uri     = "${aws_ecr_repository.render.repository_url}:${var.render_image_tag}"
  architectures = ["arm64"]
  memory_size   = var.render_memory_mb
  timeout       = 900

  ephemeral_storage { size = 2048 }
  environment {
    variables = { FINAL_BUCKET = aws_s3_bucket.videos["final"].id }
  }

  depends_on = [aws_iam_role_policy.render, aws_cloudwatch_log_group.render]
}

# Un reintento. Al segundo fallo avisa por correo (D43).
resource "aws_lambda_function_event_invoke_config" "render" {
  for_each               = aws_lambda_function.render
  function_name          = each.value.function_name
  maximum_retry_attempts = 1
  destination_config {
    on_failure { destination = aws_sns_topic.alerts.arn }
  }
  depends_on = [aws_iam_role_policy.render]
}

resource "aws_lambda_permission" "raw_upload" {
  for_each       = aws_lambda_function.render
  action         = "lambda:InvokeFunction"
  function_name  = each.value.function_name
  principal      = "s3.amazonaws.com"
  source_arn     = aws_s3_bucket.videos["raw"].arn
  source_account = local.account
}

resource "aws_s3_bucket_notification" "raw_upload" {
  for_each = aws_lambda_function.render
  bucket   = aws_s3_bucket.videos["raw"].id
  lambda_function {
    lambda_function_arn = each.value.arn
    events              = ["s3:ObjectCreated:*"]
    filter_prefix       = "raw/"
    filter_suffix       = ".mp4"
  }
  depends_on = [aws_lambda_permission.raw_upload]
}
