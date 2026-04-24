output "ecr_api_repository_url" {
  value       = module.ecr.api_repository_url
  description = "docker push target for the API image."
}

output "ecr_worker_repository_url" {
  value       = module.ecr.worker_repository_url
  description = "docker push target for the worker image."
}

output "ecs_cluster_name" {
  value = module.ecs.cluster_name
}

output "ecs_cluster_arn" {
  value = module.ecs.cluster_arn
}

output "api_alb_dns_name" {
  value       = module.ecs.alb_dns_name
  description = "HTTP on port 80 when enable_alb is true."
}
