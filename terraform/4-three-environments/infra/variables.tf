variable "docker_host" {
  description = "Set by the pipeline as TF_VAR_docker_host. A default that only works on your laptop is a default that breaks in CI."
  type        = string
}

variable "port" { type = number }
variable "bind_ip" {
  type    = string
  default = "127.0.0.1"
}

variable "envs" {
  description = "The environments the proxy routes to. The containers themselves are created by envs/<name>, in their own states."
  type        = list(string)
  default     = ["dev", "qa", "prod"]
}

variable "db_password" {
  type      = string
  sensitive = true
}
