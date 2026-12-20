#!/usr/bin/env bash
set -euo pipefail

# Creates one portable tarball containing .env, SQLite DB, and media uploads.
# Works for both the legacy EC2 layout (website/db.sqlite3) and Docker layout (data/db.sqlite3).

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

STAMP="$(date +%Y%m%d_%H%M%S)"
BACKUP_DIR="${BACKUP_DIR:-$ROOT_DIR/backups}"
OUT_FILE="$BACKUP_DIR/recursion_backup_${STAMP}.tar.gz"
STAGE_DIR="$(mktemp -d)"

cleanup() {
  rm -rf "$STAGE_DIR"
}
trap cleanup EXIT

mkdir -p "$BACKUP_DIR" "$STAGE_DIR/data"

if [ -f "$ROOT_DIR/.env" ]; then
  cp "$ROOT_DIR/.env" "$STAGE_DIR/.env"
elif [ -f "$ROOT_DIR/website/.env" ]; then
  cp "$ROOT_DIR/website/.env" "$STAGE_DIR/.env"
else
  echo "[backup] WARNING: No .env found in repo root or website/"
fi

# Prefer Docker data/db.sqlite3; fall back to legacy website/db.sqlite3
if [ -f "$ROOT_DIR/data/db.sqlite3" ]; then
  cp "$ROOT_DIR/data/db.sqlite3" "$STAGE_DIR/data/db.sqlite3"
elif [ -f "$ROOT_DIR/website/db.sqlite3" ]; then
  cp "$ROOT_DIR/website/db.sqlite3" "$STAGE_DIR/data/db.sqlite3"
else
  echo "[backup] WARNING: No db.sqlite3 found"
fi

# Prefer Docker ./media; fall back to legacy ./website/media
if [ -d "$ROOT_DIR/media" ] && [ "$(ls -A "$ROOT_DIR/media" 2>/dev/null)" ]; then
  cp -a "$ROOT_DIR/media" "$STAGE_DIR/media"
elif [ -d "$ROOT_DIR/website/media" ] && [ "$(ls -A "$ROOT_DIR/website/media" 2>/dev/null)" ]; then
  cp -a "$ROOT_DIR/website/media" "$STAGE_DIR/media"
else
  mkdir -p "$STAGE_DIR/media"
fi

tar -czf "$OUT_FILE" -C "$STAGE_DIR" .
echo "[backup] Saved portable backup: $OUT_FILE ($(du -h "$OUT_FILE" | cut -f1))"
