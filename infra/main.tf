locals {
  # The closest region that both free plans offer. Keeping the server and the
  # database together matters more than being near the visitor, because the map
  # itself is served from a worldwide network.
  render_region = "singapore"
  neon_region   = "aws-ap-southeast-1"
}

# The database: PostgreSQL with PostGIS and pgvector. Free plan, sleeps when idle.
resource "neon_project" "db" {
  name                      = "hikewise"
  org_id                    = var.neon_org_id
  region_id                 = local.neon_region
  pg_version                = 17
  history_retention_seconds = 21600 # 6 hours, the most the free plan allows

  branch {
    name          = "main"
    database_name = "hikewise"
    role_name     = "hikewise"
  }
}

resource "random_password" "django_secret_key" {
  length = 64
}

# The server: only answers questions. Free plan, sleeps after 15 quiet minutes.
resource "render_web_service" "api" {
  name              = "hikewise-api"
  plan              = "free"
  region            = local.render_region
  health_check_path = "/api/health/"

  runtime_source = {
    docker = {
      repo_url            = var.repo_url
      branch              = "main"
      context             = "./backend"
      dockerfile_path     = "./backend/Dockerfile"
      auto_deploy_trigger = "checksPass" # only after the tests pass on GitHub
      build_filter        = { paths = ["backend/**"] }
    }
  }

  env_vars = {
    DJANGO_SECRET_KEY    = { value = random_password.django_secret_key.result }
    DJANGO_ALLOWED_HOSTS = { value = ".onrender.com" }
    POSTGRES_HOST        = { value = neon_project.db.database_host }
    POSTGRES_DB          = { value = neon_project.db.database_name }
    POSTGRES_USER        = { value = neon_project.db.database_user }
    POSTGRES_PASSWORD    = { value = neon_project.db.database_password }
    POSTGRES_SSLMODE     = { value = "require" }
    ANTHROPIC_API_KEY    = { value = var.anthropic_api_key }
    QUESTIONS_PER_DAY    = { value = tostring(var.questions_per_day) }
  }
}

# The site: pages, map data and GPX files. Free, and never sleeps.
resource "render_static_site" "site" {
  name                = "hikewise"
  repo_url            = var.repo_url
  branch              = "main"
  root_directory      = "frontend"
  build_command       = "npm ci && npm run build"
  publish_path        = "dist"
  auto_deploy_trigger = "checksPass"

  env_vars = {
    VITE_MAPBOX_TOKEN = { value = var.mapbox_token }
  }

  # Files that exist are served first. Anything else tries these, in order.
  routes = [
    {
      type        = "rewrite"
      source      = "/api/*"
      destination = "${render_web_service.api.url}/api/*"
    },
    {
      type        = "rewrite"
      source      = "/*"
      destination = "/index.html"
    },
  ]

  headers = [
    { path = "/*", name = "X-Frame-Options", value = "DENY" },
    { path = "/*", name = "X-Content-Type-Options", value = "nosniff" },
    { path = "/assets/*", name = "Cache-Control", value = "public, max-age=31536000, immutable" },
    { path = "/data/*", name = "Cache-Control", value = "public, max-age=3600" },
  ]
}
