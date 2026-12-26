resource "aws_cloudfront_origin_access_control" "final" {
  name                              = "${local.name}-final"
  origin_access_control_origin_type = "s3"
  signing_behavior                  = "always"
  signing_protocol                  = "sigv4"
}

# Una hora como máximo: CloudFront no debe seguir entregando un video ya borrado (D47).
resource "aws_cloudfront_cache_policy" "final" {
  name        = "${local.name}-final"
  min_ttl     = 0
  default_ttl = 3600
  max_ttl     = 3600

  parameters_in_cache_key_and_forwarded_to_origin {
    cookies_config { cookie_behavior = "none" }
    headers_config { header_behavior = "none" }
    query_strings_config { query_string_behavior = "none" }
  }
}

resource "aws_cloudfront_distribution" "final" {
  enabled         = true
  is_ipv6_enabled = true
  comment         = "${local.name} videos finales"
  # Las clases más baratas dejan fuera a Sudamérica.
  price_class = "PriceClass_All"

  origin {
    origin_id                = "final"
    domain_name              = aws_s3_bucket.videos["final"].bucket_regional_domain_name
    origin_access_control_id = aws_cloudfront_origin_access_control.final.id
  }

  default_cache_behavior {
    target_origin_id       = "final"
    viewer_protocol_policy = "redirect-to-https"
    allowed_methods        = ["GET", "HEAD"]
    cached_methods         = ["GET", "HEAD"]
    cache_policy_id        = aws_cloudfront_cache_policy.final.id
  }

  restrictions {
    geo_restriction { restriction_type = "none" }
  }

  viewer_certificate { cloudfront_default_certificate = true }
}

data "aws_iam_policy_document" "final_read" {
  statement {
    actions   = ["s3:GetObject"]
    resources = ["${aws_s3_bucket.videos["final"].arn}/*"]
    principals {
      type        = "Service"
      identifiers = ["cloudfront.amazonaws.com"]
    }
    condition {
      test     = "StringEquals"
      variable = "AWS:SourceArn"
      values   = [aws_cloudfront_distribution.final.arn]
    }
  }
}

resource "aws_s3_bucket_policy" "final" {
  bucket = aws_s3_bucket.videos["final"].id
  policy = data.aws_iam_policy_document.final_read.json
}
