# Putting Hikewise online

Terraform creates three free things:

| What | Where | Sleeps? |
|---|---|---|
| Site: pages, map data, GPX files | Render static site, worldwide | Never |
| Server: answers questions | Render web service, Singapore | After 15 quiet minutes |
| Database: PostGIS and pgvector | Neon, Singapore | After 5 quiet minutes |

The map data only changes when it is reloaded, so it is saved as files and the map never waits for the server. Opening a walk wakes the server, so it is usually ready by the time someone asks a question.

## First time

1. Copy `secrets.example.tfvars` to `secrets.auto.tfvars` and fill it in.
2. From this folder, run `terraform init`, then `terraform plan` to see what would be created, then `terraform apply`.
3. Save the database details, and load the data from the project folder:

```
terraform output -raw database_env > ../.env.production
cd ..
docker compose build web
docker run --rm --env-file .env.production hikewise-ai-web python manage.py migrate
docker run --rm --env-file .env.production -e DATA_DIR=/data -v ./data:/data hikewise-ai-web python manage.py load_data
docker run --rm --env-file .env.production -e DATA_DIR=/data -v ./data:/data hikewise-ai-web python manage.py load_documents
```

4. Limit the Mapbox token to the site's address.

`load_data` needs the downloaded fire file, so run `fetch_data` first on a new computer.

## Photo storage

Neon's Terraform tool cannot create storage yet, so this was done once through their API:

1. Two buckets on the `main` branch: `hikewise-photos-private` (private) and `hikewise-photos-public` (`public_read`).
2. One credential with the `storage:read` and `storage:write` scopes.

Photos wait in the private bucket. Approving one copies it to the public bucket. To review photos, create a login once with `docker run --rm -it --env-file .env.production hikewise-ai-web python manage.py createsuperuser`, then open `/admin/` on the server's own address.

The plant list is loaded like the other data, with `load_plants` and then `load_weeds`.

## A limit of Render's Terraform tool

It can create a free server but not change one, because it always sends a setting that only paid plans accept. So settings added later go in a `render_env_group` linked to the server. To change one of the server's first settings, edit it in Render's dashboard.

## Later changes

Pushing to `main` updates the site and the server once the tests pass. If a change adds a migration, run the `migrate` command above first. After loading new data, run `docker compose run --rm web python manage.py export_site_data` and commit the files.

## Taking it down

`terraform destroy` removes everything listed above.
