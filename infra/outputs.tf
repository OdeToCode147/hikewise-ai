output "site_url" {
  value = render_static_site.site.url
}

output "api_url" {
  value = render_web_service.api.url
}

# Used once, to load the data from a laptop:
#   terraform output -raw database_env > ../.env.production
output "database_env" {
  sensitive = true
  value     = <<-EOT
    DJANGO_SECRET_KEY=only-for-loading-data
    POSTGRES_HOST=${neon_project.db.database_host}
    POSTGRES_DB=${neon_project.db.database_name}
    POSTGRES_USER=${neon_project.db.database_user}
    POSTGRES_PASSWORD=${neon_project.db.database_password}
    POSTGRES_SSLMODE=require
  EOT
}
