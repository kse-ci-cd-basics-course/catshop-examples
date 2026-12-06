output "container" {
  description = "What the proxy routes to. Handy in a plan diff."
  value       = docker_container.app.name
}
