module "ecr" {
  source = "./modules/ecr"

  project_name = var.project_name
}

module "ecs" {
  source = "./modules/ecs"

  project_name           = var.project_name
  enable_alb             = var.enable_alb
  api_container_image    = var.api_container_image
  api_container_port     = var.api_container_port
  alb_health_check_path  = var.alb_health_check_path
  worker_container_image = var.worker_container_image
  api_desired_count      = var.api_desired_count
  worker_desired_count   = var.worker_desired_count
  fargate_cpu            = var.fargate_cpu
  fargate_memory         = var.fargate_memory
}
