
#!/usr/bin/env bash

set -Eeuo pipefail

APP_DIR="${APP_DIR:-$HOME/ReviewRadar}"
BRANCH="feature/ir-search-engine"
TARGET_SHA="${1:?Usage: deploy.sh COMMIT_SHA}"

cd "$APP_DIR"

echo "========================================"
echo "ReviewRadar Deployment"
echo "Target commit: $TARGET_SHA"
echo "========================================"

# Prevent simultaneous deployments
exec 9>"$APP_DIR/.deploy.lock"
flock -n 9 || {
    echo "Another deployment is running."
    exit 1
}

# Validate commit SHA
if [[ ! "$TARGET_SHA" =~ ^[0-9a-f]{40}$ ]]; then
    echo "Invalid commit SHA."
    exit 1
fi

# Ensure tracked files are clean
if ! git diff --quiet || ! git diff --cached --quiet; then
    echo "Working tree contains tracked changes."
    exit 1
fi

# Verify dataset
if [[ ! -s data/philadelphia_yelp_enriched.csv ]]; then
    echo "Required dataset is missing."
    exit 1
fi

PREVIOUS_SHA="$(git rev-parse HEAD)"

echo "[1/5] Fetching repository..."

git fetch origin "$BRANCH"

REMOTE_SHA="$(git rev-parse FETCH_HEAD)"

if [[ "$TARGET_SHA" != "$REMOTE_SHA" ]]; then
    echo "Target commit is not the latest branch commit."
    exit 1
fi

echo "[2/5] Checking out tested commit..."

git checkout --detach "$TARGET_SHA"

echo "[3/5] Building Docker images..."

if ! docker compose build; then
    git checkout --detach "$PREVIOUS_SHA"
    echo "Build failed. Existing containers were not replaced."
    exit 1
fi

echo "[4/5] Updating containers..."

docker compose up -d \
    --force-recreate \
    --wait \
    --wait-timeout 180

echo "[5/5] Running health checks..."

curl --fail --silent --show-error \
    --retry 10 \
    --retry-delay 5 \
    --max-time 10 \
    http://localhost:8080/api/health

echo

docker compose ps

echo "========================================"
echo "Deployment successful."
echo "Previous commit: $PREVIOUS_SHA"
echo "Deployed commit: $TARGET_SHA"
echo "========================================"
