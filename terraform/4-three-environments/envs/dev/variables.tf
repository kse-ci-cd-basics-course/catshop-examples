variable "docker_host" { type = string }

variable "image" {
  description = "Handed in by the pipeline, by digest. The SAME digest reaches all three roots - that is what promotion means."
  type        = string
}

variable "network" {
  description = "The shared network's name, from the infra root's output."
  type        = string
  default     = "catshop"
}

variable "db_password" {
  type      = string
  sensitive = true
}

variable "log_level" { type = string }
