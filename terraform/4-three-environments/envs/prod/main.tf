# The prod root. Thin on purpose: a backend, a provider, and one module call.
#
# Everything that makes prod different from the other two is HERE. Everything
# the three have in common is in ../../modules/app. If you find yourself
# editing the same line in all three roots, that line is in the wrong file.

terraform {
  required_version = ">= 1.6"
  required_providers {
    docker = { source = "kreuzwerker/docker", version = "~> 3.0" }
  }

  # Its own state. This is the blast radius: `terraform destroy` run here can
  # only reach what is in THIS state file, and production is not in it.
  cloud {}
}

provider "docker" {
  host = var.docker_host
}

module "app" {
  source = "../../modules/app"

  env         = "prod"
  image       = var.image
  network     = var.network
  db_password = var.db_password
  log_level   = var.log_level
}

output "container" { value = module.app.container }
