#!/usr/bin/env sh
set -eu

# Run on the production server from the checked-out project directory.
# Back up the database before running migrations or deploying a new release.
ROOT="$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)"
cd "$ROOT"

if [ ! -f .env.production ]; then
  echo "Missing root .env.production. Copy .env.production.example and configure real secrets." >&2
  exit 1
fi
if [ ! -f backend/.env.production ]; then
  echo "Missing backend/.env.production. Configure it before deployment." >&2
  exit 1
fi

python scripts/check_production_env.py

# Build first. If the build fails, the currently running containers remain untouched.
docker compose --env-file .env.production build

# Apply schema migrations before replacing the running API.
docker compose --env-file .env.production run --rm backend alembic upgrade head

# Start the new application containers.
docker compose --env-file .env.production up -d --remove-orphans

echo "Deployment commands completed. Verify /health, /ready, login, document access and payment test mode."
