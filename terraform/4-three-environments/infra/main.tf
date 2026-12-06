# The shared half, and its own state.
#
# Network, volume, database and proxy outlive any one environment: destroying
# qa must not take the database with it. That is the whole reason this is a
# fourth root rather than something the dev root happens to own.

terraform {
  required_version = ">= 1.6"
  required_providers {
    docker = { source = "kreuzwerker/docker", version = "~> 3.0" }
  }
  cloud {} # organization and workspace come from the environment
}

provider "docker" {
  host = var.docker_host
}

resource "docker_network" "catshop" { name = "catshop" }

resource "docker_volume" "pgdata" { name = "catshop-pgdata" }

# One server, three databases. This is what most teams do for non-production
# and what nobody sane does for production - said out loud rather than hidden,
# because the honest version of a constraint teaches more than a pretend one.
resource "docker_container" "db" {
  name  = "db"
  image = docker_image.postgres.image_id

  networks_advanced { name = docker_network.catshop.name }

  # No ports block. A database on a host port is reachable by anything that can
  # route to the box.
  env = [
    "POSTGRES_USER=catshop",
    "POSTGRES_PASSWORD=${var.db_password}",
    "POSTGRES_DB=catshop_dev",
  ]

  volumes {
    volume_name    = docker_volume.pgdata.name
    container_path = "/var/lib/postgresql/data"
  }

  upload {
    file    = "/docker-entrypoint-initdb.d/10-envs.sql"
    content = <<-SQL
      CREATE DATABASE catshop_qa   OWNER catshop;
      CREATE DATABASE catshop_prod OWNER catshop;
    SQL
  }

  restart = "unless-stopped"
}

resource "docker_image" "postgres" {
  name         = "postgres:16-alpine"
  keep_locally = true
}

resource "docker_image" "nginx" {
  name         = "nginx:1.27-alpine"
  keep_locally = true
}

# The only published port in the entire system.
resource "docker_container" "proxy" {
  name  = "proxy"
  image = docker_image.nginx.image_id

  networks_advanced { name = docker_network.catshop.name }

  ports {
    internal = 8080
    external = var.port
    ip       = var.bind_ip
  }

  upload {
    file    = "/etc/nginx/conf.d/default.conf"
    content = templatefile("${path.module}/nginx.conf.tftpl", { envs = var.envs })
  }

  restart = "unless-stopped"
}
