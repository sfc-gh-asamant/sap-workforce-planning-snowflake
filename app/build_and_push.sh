#!/usr/bin/env bash
# Build the Next.js app image (linux/amd64) and push it to the Snowflake image repository.
# Run once from a machine with Docker + Snowflake CLI (`snow`). Workspaces can't build images.
#   bash app/build_and_push.sh            # uses config.env
set -euo pipefail
cd "$(dirname "$0")/.."
PY="${PYTHON:-python3}"

# Create the image repo (idempotent) and print its URL
REPO_URL=$("$PY" scripts/07_deploy_app.py --repo-only | tail -1)
TAG="${WP_IMAGE_TAG:-latest}"
IMAGE="$REPO_URL/workforce-planning-app:$TAG"
CONN="$(grep -E '^SNOWFLAKE_CONNECTION_NAME=' config.env | cut -d= -f2)"

echo "Logging in to ${REPO_URL%%/*}"
snow spcs image-registry login -c "${CONN:-default}"

echo "Building $IMAGE"
docker buildx build --platform linux/amd64 -t "$IMAGE" --push app
echo "Pushed $IMAGE"
