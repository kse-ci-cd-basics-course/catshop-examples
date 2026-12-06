output "network" {
  description = "Passed to each environment root as a variable. Reading it across states with a remote-state data source would couple four states together; a variable keeps them independent."
  value       = docker_network.catshop.name
}

output "url" {
  value = "http://${var.bind_ip}:${var.port}"
}
