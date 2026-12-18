import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.environ.get("DATA_DIR", BASE_DIR.parent / "data"))
# Where export_site_data saves files for the static site.
SITE_DATA_DIR = Path(
    os.environ.get("SITE_DATA_DIR", BASE_DIR.parent / "frontend" / "public" / "data")
)

# No default: the app should refuse to start without a secret key.
SECRET_KEY = os.environ["DJANGO_SECRET_KEY"]
DEBUG = os.environ.get("DJANGO_DEBUG", "false").lower() == "true"
ALLOWED_HOSTS = os.environ.get("DJANGO_ALLOWED_HOSTS", "").split(",")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.gis",
    "django.contrib.messages",
    "django.contrib.postgres",
    "django.contrib.sessions",
    "django.contrib.staticfiles",
    "rest_framework",
    "trails",
    "assistant",
    "community",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.middleware.gzip.GZipMiddleware",
    "django.middleware.common.CommonMiddleware",
    # Only the private review page at /admin/ needs these.
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ]
        },
    }
]

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
        "OPTIONS": {"min_length": 14},
    },
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
]
# Send the login cookie over HTTPS only, except on a laptop.
SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = not DEBUG

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.contrib.gis.db.backends.postgis",
        "NAME": os.environ["POSTGRES_DB"],
        "USER": os.environ["POSTGRES_USER"],
        "PASSWORD": os.environ["POSTGRES_PASSWORD"],
        "HOST": os.environ.get("POSTGRES_HOST", "localhost"),
        "PORT": os.environ.get("POSTGRES_PORT", "5432"),
        # The online database refuses connections that are not encrypted.
        "OPTIONS": {"sslmode": os.environ.get("POSTGRES_SSLMODE", "prefer")},
    }
}

REST_FRAMEWORK = {
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    # The API is public and read only, so there are no user accounts.
    "DEFAULT_AUTHENTICATION_CLASSES": [],
    "UNAUTHENTICATED_USER": None,
}

# The host's proxy handles HTTPS and says so in this header.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

# Send errors to the host's log page. Django hides them by default when DEBUG is off.
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["console"], "level": "WARNING"},
}

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "static"

# Photos waiting for review are private. Approved ones are copied to the public place.
PHOTOS_DIR = DATA_DIR / "photos"
PHOTO_BUCKET_URL = os.environ.get("PHOTO_BUCKET_URL", "")


def photo_storage(name):
    """Online photos go to storage that works like Amazon S3. On a laptop, to a folder."""
    if not PHOTO_BUCKET_URL:
        return {
            "BACKEND": "django.core.files.storage.FileSystemStorage",
            "OPTIONS": {"location": PHOTOS_DIR / name, "allow_overwrite": True},
        }
    return {
        "BACKEND": "storages.backends.s3.S3Storage",
        "OPTIONS": {
            "bucket_name": f"hikewise-photos-{name}",
            "endpoint_url": PHOTO_BUCKET_URL,
            "access_key": os.environ["PHOTO_BUCKET_KEY"],
            "secret_key": os.environ["PHOTO_BUCKET_SECRET"],
            "region_name": os.environ["PHOTO_BUCKET_REGION"],
            "addressing_style": "path",
            "default_acl": None,
            # Short, so that a deleted photo also disappears quickly.
            "object_parameters": {"CacheControl": "public, max-age=60"},
        },
    }


STORAGES = {
    "default": photo_storage("private"),
    "private_photos": photo_storage("private"),
    "public_photos": photo_storage("public"),
    "staticfiles": {
        "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"
    },
}

LANGUAGE_CODE = "en-au"
TIME_ZONE = "Australia/Melbourne"
USE_TZ = True
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Optional. Without a key, the map works and only the question box is off.
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
CLAUDE_MODEL = "claude-haiku-5-5"
# Keeps spending small. Each question costs well under one US cent.
QUESTIONS_PER_DAY = int(os.environ.get("QUESTIONS_PER_DAY", "30"))
# Stops one visitor using up the whole day's questions.
QUESTIONS_PER_VISITOR = "8/day"

# Optional. Without a key, photos can still be shared, just without plant names.
PLANTNET_API_KEY = os.environ.get("PLANTNET_API_KEY", "")
# Pl@ntNet allows 500 photos a day for free, and photo storage is limited too.
PHOTOS_PER_DAY = 50
PHOTOS_PER_VISITOR = "6/day"
VOTES_PER_VISITOR = "60/day"
