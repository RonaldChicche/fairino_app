output "raw_bucket" { value = aws_s3_bucket.videos["raw"].id }
output "final_bucket" { value = aws_s3_bucket.videos["final"].id }
output "video_domain" { value = aws_cloudfront_distribution.final.domain_name }
output "render_repository" { value = aws_ecr_repository.render.repository_url }
output "alerts_topic" { value = aws_sns_topic.alerts.arn }
output "edge_things" { value = [for t in aws_iot_thing.edge : t.name] }
