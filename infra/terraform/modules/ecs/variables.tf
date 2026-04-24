variable "project_name" {
  type = string
}

variable "enable_alb" {
  type = bool
}

variable "api_container_image" {
  type = string
}

variable "api_container_port" {
  type = number
}

variable "alb_health_check_path" {
  type = string
}

variable "worker_container_image" {
  type = string
}

variable "api_desired_count" {
  type = number
}

variable "worker_desired_count" {
  type = number
}

variable "fargate_cpu" {
  type = number
}

variable "fargate_memory" {
  type = number
}
