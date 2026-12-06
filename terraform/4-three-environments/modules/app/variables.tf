variable "env" {
  description = "dev, qa or prod. Decides the container name, the database and the route."
  type        = string
}

variable "image" {
  description = "The image to run, pinned by digest: ghcr.io/owner/app@sha256:... A tag here would let the three environments drift apart silently."
  type        = string

  validation {
    condition     = can(regex("@sha256:", var.image))
    error_message = "Pin the image by digest. A tag is a pointer somebody can move, and then prod is not what qa tested."
  }
}

variable "network" {
  description = "The shared network, created by ../../infra."
  type        = string
}

variable "db_password" {
  description = "Read from this environment's secret. Never typed into a root."
  type        = string
  sensitive   = true
}

variable "log_level" {
  description = "One of the things that genuinely differs between environments."
  type        = string
  default     = "info"
}
