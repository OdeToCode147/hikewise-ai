# The values go in infra/secrets.auto.tfvars, which git ignores.
# See secrets.example.tfvars for where to find each one.

variable "neon_api_key" {
  type      = string
  sensitive = true
}

variable "neon_org_id" {
  type = string
}

variable "render_api_key" {
  type      = string
  sensitive = true
}

variable "render_owner_id" {
  type = string
}

variable "anthropic_api_key" {
  type      = string
  sensitive = true
}

variable "mapbox_token" {
  description = "A public token that only works on the site's own address."
  type        = string
}

variable "plantnet_api_key" {
  type      = string
  sensitive = true
}

# Photo storage is made through Neon's API, because their Terraform tool does not
# support it yet. See the README in this folder.
variable "photo_bucket_url" {
  type = string
}

variable "photo_bucket_region" {
  type = string
}

variable "photo_bucket_key" {
  type      = string
  sensitive = true
}

variable "photo_bucket_secret" {
  type      = string
  sensitive = true
}

variable "questions_per_day" {
  description = "Caps the AI bill. 30 a day costs at most about US$2 a month."
  type        = number
  default     = 30
}

variable "repo_url" {
  type    = string
  default = "https://github.com/OdeToCode147/hikewise-ai"
}
