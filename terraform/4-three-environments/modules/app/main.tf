# What an environment IS. Written once, called three times.
#
# The rule that decides what lives here: anything you would otherwise write
# three times. If a line differs between dev and prod, it is a variable and
# its value belongs in the root that calls this.

terraform {
  required_providers {
    docker = { source = "kreuzwerker/docker", version = "~> 3.0" }
  }
}

resource "docker_image" "app" {
  name         = var.image # pinned BY DIGEST by the caller, never a tag
  keep_locally = true
}

resource "docker_container" "app" {
  name  = "app-${var.env}" # the name the shared proxy routes to
  image = docker_image.app.image_id

  # The proxy reaches this on the shared network. No ports block: an
  # environment is not individually reachable from the internet, and the one
  # published port in this whole system belongs to the proxy.
  networks_advanced { name = var.network }

  env = [
    "APP_ENV=${var.env}",
    "DATABASE_URL=postgresql://catshop:${var.db_password}@db:5432/catshop_${var.env}",
    "LOG_LEVEL=${var.log_level}",
  ]

  healthcheck {
    test     = ["CMD", "python", "-c", "import urllib.request;urllib.request.urlopen('http://localhost:8080/health')"]
    interval = "10s"
    retries  = 3
  }

  restart = "unless-stopped"
}
