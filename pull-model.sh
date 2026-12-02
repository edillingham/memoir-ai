#!/usr/bin/env bash

set -euo pipefail

CONTAINER="memoir-ollama"
NETWORK="memoir-ai_memoir-access"

if [[ $# -ne 1 ]]; then
    echo "Usage: $0 <model:tag>"
    exit 1
fi

# Temporarily enable internet access.
docker network connect "$NETWORK" "$CONTAINER"

# Restore network isolation on exit, including failed downloads.
trap 'docker network disconnect "$NETWORK" "$CONTAINER"' EXIT

# Download the requested model.
docker exec "$CONTAINER" ollama pull "$1"

# Display installed models.
docker exec "$CONTAINER" ollama list
