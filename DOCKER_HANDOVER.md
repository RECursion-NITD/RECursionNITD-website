# Docker Deployment & 4-Step AWS Handover Guide

This Docker setup packages the entire **RECursionNITD-website** backend into 3 containers so migrating between AWS accounts (or any VPS) takes **~5 minutes** with zero manual Python/Nginx/Certbot setup:

- **`web`**: Python 3.11 + Django + Gunicorn + `g++`, `java`, `node` (coding judge) + Pillow WebP codecs
- **`redis`**: Redis 7 cache
- **`caddy`**: Reverse proxy + **automatic HTTPS** (replaces Nginx + Certbot)

> **Your current live non-Docker EC2 server is untouched** until you choose to switch over.

---

## Handover to a New AWS Account (4 Steps)

### 1. Create a Backup on the Old Server
```bash
cd ~/RECursionNITD-website
bash scripts/backup.sh
# Produces backups/recursion_backup_YYYYMMDD_HHMMSS.tar.gz containing .env, data/db.sqlite3, and media/
```
Copy that single tarball off the old server (via `scp` to your laptop, then `scp` to the new server).

### 2. Launch a Fresh Ubuntu EC2 & Install Docker
In the new AWS account:
- Launch an Ubuntu 22.04/24.04 EC2 instance (Security Group inbound rules: TCP `22`, `80`, `443`).
- SSH in and install Docker:
  ```bash
  curl -fsSL https://get.docker.com | sh
  sudo usermod -aG docker ubuntu
  # Log out and back in so docker works without sudo
  ```

### 3. Clone Repo, Restore Backup & Start
```bash
git clone -b dev-api https://github.com/RECursion-NITD/RECursionNITD-website.git
cd RECursionNITD-website
tar -xzf ~/recursion_backup_*.tar.gz -C .
docker compose up -d --build
```
Check health:
```bash
docker compose ps
docker compose logs -f web
```
*(Optional on a brand-new empty DB only: pass `SEED_ON_START=true docker compose up -d` once to run `seed_cs_core` and `seed_labs`.)*

### 4. Switch DNS in Cloudflare
In **Cloudflare → DNS**, update the **`api.recursionnitd.in`** `A` record to the **new EC2 public IP** (leave proxy status as DNS only while Caddy verifies SSL on the first request). Caddy automatically issues a fresh HTTPS certificate in seconds.

---

## Day-to-Day Commands
```bash
docker compose up -d --build          # rebuild & deploy latest code
docker compose exec web python manage.py migrate
docker compose exec web python manage.py createsuperuser
bash scripts/backup.sh                # create portable backup tarball
```

## Switching an Existing Non-Docker EC2 In-Place
If you migrate on the **same** EC2 instance instead of launching a fresh one, stop and disable host Nginx and Gunicorn first so Caddy can bind ports `80` and `443`:
```bash
sudo systemctl stop nginx gunicorn
sudo systemctl disable nginx gunicorn
```

## Updating GitHub Actions Auto-Deploy After Switching to Docker
Once you switch production from `gunicorn.service` to Docker Compose:
1. Re-register the GitHub self-hosted runner (`--replace`) on the new EC2 with label `ec2-backend`.
2. Replace the `deploy` job steps in `.github/workflows/deploy-backend.yml` with the snippet below (leave the `test` job unchanged; `migrate` and `collectstatic` already run inside `docker/entrypoint.sh`):
   ```yaml
      - name: Pull, back up, and redeploy Docker Compose stack
        run: |
          set -euo pipefail
          cd /home/ubuntu/RECursionNITD-website

          BEFORE_SHA=$(git rev-parse HEAD)
          git fetch origin dev-api
          git checkout dev-api
          git pull --ff-only origin dev-api
          AFTER_SHA=$(git rev-parse HEAD)

          bash scripts/backup.sh
          ls -t backups/recursion_backup_*.tar.gz | tail -n +6 | xargs -r rm -f

          docker compose up -d --build

          if [ "$BEFORE_SHA" != "$AFTER_SHA" ] && git diff --name-only "$BEFORE_SHA" "$AFTER_SHA" | grep -q 'seed_cs_core.py$'; then
            docker compose exec -T web python manage.py seed_cs_core
          fi
          if [ "$BEFORE_SHA" != "$AFTER_SHA" ] && git diff --name-only "$BEFORE_SHA" "$AFTER_SHA" | grep -q 'seed_labs.py$'; then
            docker compose exec -T web python manage.py seed_labs
          fi

          sleep 5
          curl -fsS --resolve api.recursionnitd.in:443:127.0.0.1 https://api.recursionnitd.in/api/labs/ > /dev/null || curl -fsS https://api.recursionnitd.in/api/labs/ > /dev/null
   ```

---

## Important Note on `docker-compose.yml` Healthcheck
The `web` service healthcheck probes `http://127.0.0.1:8000/api/labs/`. Make sure `.env` includes `127.0.0.1,localhost` in `ALLOWED_HOSTS` alongside `api.recursionnitd.in`.
