FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1

# GeoDjango needs these system libraries to read and write map shapes.
RUN apt-get update \
    && apt-get install -y --no-install-recommends gdal-bin libgdal-dev libgeos-dev libproj-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Save the search model (65 MB) in the image, so the app never downloads it later.
ENV FASTEMBED_CACHE_PATH=/models
RUN python -c "from fastembed import TextEmbedding; TextEmbedding('BAAI/bge-small-en-v1.5')"
ENV HF_HUB_OFFLINE=1

COPY . .
# The review page needs its styles. Any key works here, because nothing is stored.
RUN DJANGO_SECRET_KEY=build POSTGRES_DB=- POSTGRES_USER=- POSTGRES_PASSWORD=- \
    python manage.py collectstatic --noinput

# One process, because each needs its own copy of the search model in memory.
# Threads let it serve others while one question waits for the AI.
CMD ["sh", "-c", "gunicorn config.wsgi --bind 0.0.0.0:${PORT:-8000} --workers 1 --threads 4 --timeout 120"]
