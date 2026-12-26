# Sin versiones a propósito: un video borrado tiene que desaparecer de verdad (D47).
resource "aws_s3_bucket" "videos" {
  for_each = toset(["raw", "final"])
  bucket   = "${local.name}-${each.key}-${local.account}"
}

resource "aws_s3_bucket_public_access_block" "videos" {
  for_each                = aws_s3_bucket.videos
  bucket                  = each.value.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

# La limpieza diaria borra los finales a su plazo (D47). Los 30 días son solo la red por si falla.
resource "aws_s3_bucket_lifecycle_configuration" "videos" {
  for_each = { raw = 1, final = 30 }
  bucket   = aws_s3_bucket.videos[each.key].id

  rule {
    id     = "expire"
    status = "Enabled"
    filter {}
    expiration { days = each.value }
    abort_incomplete_multipart_upload { days_after_initiation = 1 }
  }
}
