output "cluster_id" {
  value = aws_ecs_cluster.this.id
}

output "cluster_arn" {
  value = aws_ecs_cluster.this.arn
}

output "cluster_name" {
  value = aws_ecs_cluster.this.name
}

output "alb_dns_name" {
  value       = length(aws_lb.api) > 0 ? aws_lb.api[0].dns_name : null
  description = "Public DNS of the API ALB when enable_alb is true."
}
