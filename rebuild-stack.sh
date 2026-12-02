#!/usr/bin/env bash

set -euo pipefail

cd "$(dirname "$(realpath "$0")")"

COMPOSE=(
    docker compose
    -f compose.yaml
    -f compose.tts.yaml
)

echo "Validating Compose configuration..."
"${COMPOSE[@]}" config --quiet

echo "Rebuilding and recreating memoir stack..."
"${COMPOSE[@]}" up \
    --detach \
    --build \
    --force-recreate \
    --wait \
    --wait-timeout 180

echo
echo "Container status:"
"${COMPOSE[@]}" ps
