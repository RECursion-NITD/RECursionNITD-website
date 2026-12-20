FROM python:3.11-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

# System dependencies:
# - default-libmysqlclient-dev, pkg-config, build-essential: mysqlclient & C++ coding judge (g++)
# - default-jdk-headless, nodejs: Java & JS coding judge execution
# - libwebp-dev, libjpeg-dev, zlib1g-dev: Pillow WebP/image upload processing
# - curl: container healthcheck
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    default-libmysqlclient-dev \
    pkg-config \
    g++ \
    default-jdk-headless \
    nodejs \
    libwebp-dev \
    libjpeg62-turbo-dev \
    zlib1g-dev \
    curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --upgrade pip \
    && pip install -r requirements.txt \
    && pip install "gunicorn>=22.0,<24.0" "django-redis>=5.4,<6.0" "redis>=5.0,<6.0"

COPY . .
COPY docker/entrypoint.sh /usr/local/bin/docker-entrypoint.sh
RUN chmod +x /usr/local/bin/docker-entrypoint.sh \
    && mkdir -p /app/data /app/website/media /app/website/staticfiles

WORKDIR /app/website

EXPOSE 8000

ENTRYPOINT ["docker-entrypoint.sh"]
