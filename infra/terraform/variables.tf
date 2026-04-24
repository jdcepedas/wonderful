variable "aws_region" {
  type        = string
  description = "AWS region for all resources."
  default     = "us-east-1"
}

variable "project_name" {
  type        = string
  description = "Short name prefix for resources (e.g. wonderful)."
  default     = "wonderful"
}

variable "enable_alb" {
  type        = bool
  description = "If true, create a public ALB in front of the API service."
  default     = false
}

variable "api_container_image" {
  type        = string
  description = "Container image URI for the API task (use your ECR URL after build/push)."
  default     = "public.ecr.aws/docker/library/nginx:alpine"
}

variable "api_container_port" {
  type        = number
  description = "Container port for the API (8000 for FastAPI uvicorn default)."
  default     = 80
}

variable "alb_health_check_path" {
  type        = string
  description = "ALB target group health check path (use /health for FastAPI)."
  default     = "/"
}

variable "worker_container_image" {
  type        = string
  description = "Container image URI for the worker task."
  default     = "public.ecr.aws/docker/library/busybox:stable"
}

variable "api_desired_count" {
  type        = number
  description = "Desired Fargate task count for the API service."
  default     = 1
}

variable "worker_desired_count" {
  type        = number
  description = "Desired Fargate task count for the worker (often 0 until EventBridge schedules runs)."
  default     = 0
}

variable "fargate_cpu" {
  type        = number
  description = "Fargate CPU units (256 = 0.25 vCPU)."
  default     = 256
}

variable "fargate_memory" {
  type        = number
  description = "Fargate memory (MiB)."
  default     = 512
}
