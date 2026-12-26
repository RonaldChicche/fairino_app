resource "aws_iot_thing" "edge" {
  for_each = var.edge_devices
  name     = "${local.name}-${each.key}"
}

# Solo conectar y publicar. Sin Subscribe ni Receive: nadie manda órdenes al equipo por internet (D43, D58).
# El certificado se registra aparte, con la clave privada creada en el equipo: aquí quedaría en el estado (D59).
data "aws_iam_policy_document" "edge" {
  statement {
    actions   = ["iot:Connect"]
    resources = ["arn:aws:iot:${local.region}:${local.account}:client/$${iot:Connection.Thing.ThingName}"]
    condition {
      test     = "Bool"
      variable = "iot:Connection.Thing.IsAttached"
      values   = ["true"]
    }
  }
  statement {
    actions = ["iot:Publish"]
    resources = [
      "arn:aws:iot:${local.region}:${local.account}:topic/$aws/things/$${iot:Connection.Thing.ThingName}/shadow/update",
      "arn:aws:iot:${local.region}:${local.account}:topic/${local.name}/logs/$${iot:Connection.Thing.ThingName}",
    ]
  }
}

resource "aws_iot_policy" "edge" {
  name   = "${local.name}-edge"
  policy = data.aws_iam_policy_document.edge.json
}

data "aws_iam_policy_document" "iot_assume" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["iot.amazonaws.com"]
    }
    condition {
      test     = "StringEquals"
      variable = "aws:SourceAccount"
      values   = [local.account]
    }
  }
}

resource "aws_iam_role" "iot_rules" {
  name               = "${local.name}-iot-rules"
  assume_role_policy = data.aws_iam_policy_document.iot_assume.json
}

data "aws_iam_policy_document" "iot_rules" {
  statement {
    actions   = ["logs:CreateLogStream", "logs:PutLogEvents", "logs:DescribeLogStreams"]
    resources = ["${aws_cloudwatch_log_group.edge.arn}:*"]
  }
  statement {
    actions   = ["sqs:SendMessage"]
    resources = [aws_sqs_queue.offline.arn]
  }
}

resource "aws_iam_role_policy" "iot_rules" {
  role   = aws_iam_role.iot_rules.id
  policy = data.aws_iam_policy_document.iot_rules.json
}

resource "aws_cloudwatch_log_group" "edge" {
  name              = "/${local.name}/edge"
  retention_in_days = var.log_retention_days
}

resource "aws_iot_topic_rule" "logs" {
  name        = replace("${local.name}-logs", "-", "_")
  enabled     = true
  sql         = "SELECT * FROM '${local.name}/logs/+'"
  sql_version = "2016-03-23"
  cloudwatch_logs {
    log_group_name = aws_cloudwatch_log_group.edge.name
    role_arn       = aws_iam_role.iot_rules.arn
  }
}

# Un apagado normal no avisa: solo interesa la conexión que se corta.
resource "aws_iot_topic_rule" "offline" {
  name        = replace("${local.name}-offline", "-", "_")
  enabled     = true
  sql         = "SELECT clientId, timestamp FROM '$aws/events/presence/disconnected/+' WHERE startswith(clientId, '${local.name}-') AND clientInitiatedDisconnect = false"
  sql_version = "2016-03-23"
  sqs {
    queue_url  = aws_sqs_queue.offline.url
    role_arn   = aws_iam_role.iot_rules.arn
    use_base64 = false
  }
}

# El minuto de espera descarta los cortes breves antes de avisar (D58).
resource "aws_sqs_queue" "offline" {
  name                       = "${local.name}-offline"
  delay_seconds              = 60
  message_retention_seconds  = 3600
  visibility_timeout_seconds = 60
}

data "archive_file" "offline_check" {
  type        = "zip"
  source_file = "${path.module}/offline_check/handler.py"
  output_path = "${path.module}/.terraform/offline_check.zip"
}

resource "aws_iam_role" "offline_check" {
  name               = "${local.name}-offline-check"
  assume_role_policy = data.aws_iam_policy_document.lambda_assume.json
}

data "aws_iam_policy_document" "offline_check" {
  statement {
    actions   = ["sqs:ReceiveMessage", "sqs:DeleteMessage", "sqs:GetQueueAttributes"]
    resources = [aws_sqs_queue.offline.arn]
  }
  statement {
    actions   = ["iot:GetThingShadow"]
    resources = [for t in aws_iot_thing.edge : t.arn]
  }
  statement {
    actions   = ["sns:Publish"]
    resources = [aws_sns_topic.alerts.arn]
  }
  statement {
    actions   = ["logs:CreateLogStream", "logs:PutLogEvents"]
    resources = ["${aws_cloudwatch_log_group.offline_check.arn}:*"]
  }
}

resource "aws_iam_role_policy" "offline_check" {
  role   = aws_iam_role.offline_check.id
  policy = data.aws_iam_policy_document.offline_check.json
}

resource "aws_cloudwatch_log_group" "offline_check" {
  name              = "/aws/lambda/${local.name}-offline-check"
  retention_in_days = var.log_retention_days
}

resource "aws_lambda_function" "offline_check" {
  function_name    = "${local.name}-offline-check"
  role             = aws_iam_role.offline_check.arn
  runtime          = "python3.13"
  architectures    = ["arm64"]
  handler          = "handler.handler"
  filename         = data.archive_file.offline_check.output_path
  source_code_hash = data.archive_file.offline_check.output_base64sha256
  timeout          = 20
  environment {
    variables = { TOPIC_ARN = aws_sns_topic.alerts.arn }
  }
  depends_on = [aws_iam_role_policy.offline_check, aws_cloudwatch_log_group.offline_check]
}

resource "aws_lambda_event_source_mapping" "offline_check" {
  event_source_arn = aws_sqs_queue.offline.arn
  function_name    = aws_lambda_function.offline_check.arn
  batch_size       = 1
  depends_on       = [aws_iam_role_policy.offline_check]
}
