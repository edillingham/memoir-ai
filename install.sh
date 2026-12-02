#!/usr/bin/env bash

set -euo pipefail

cd "$(dirname "$(realpath "$0")")"

COMPOSE=(docker compose -f compose.yaml -f compose.tts.yaml)

# Check prerequisites
for cmd in docker curl sha256sum tar openssl python3; do
    command -v "$cmd" >/dev/null || {
        echo "Missing prerequisite: $cmd" >&2
        exit 1
    }
done

docker info >/dev/null
docker compose version >/dev/null

# Generate application secret without replacing an existing one
if [[ ! -f .env ]]; then
    (
        umask 077
        printf 'WEBUI_SECRET_KEY=%s\n' "$(openssl rand -hex 32)" > .env
    )
fi

# Create runtime directories
mkdir -p data/ollama data/open-webui archive/interviews

"${COMPOSE[@]}" config --quiet

# Download speech recognition and synthesis assets
./scripts/provision-assets.sh

# Pull all required container images, including pull_policy: never images
images=$("${COMPOSE[@]}" config --images | sort -u)

while IFS= read -r image; do
    docker pull "$image"
done <<< "$images"

# Start Ollama for model provisioning
"${COMPOSE[@]}" up -d --no-deps --pull never ollama

# Resolve the selected model from the Compose environment
MODEL=$("${COMPOSE[@]}" config --environment | sed -n 's/^OLLAMA_MODEL=//p')
MODEL="${MODEL:-qwen2.5:3b}"

./pull-model.sh "$MODEL"

# Verify the known default model
if [[ "$MODEL" == "qwen2.5:3b" ]]; then
    python3 - <<'VERIFY'
import json
from pathlib import Path

expected = Path("config/ollama/qwen2.5-3b.json")
actual = Path(
    "data/ollama/models/manifests/"
    "registry.ollama.ai/library/qwen2.5/3b"
)

if json.loads(expected.read_text()) != json.loads(actual.read_text()):
    raise SystemExit("Ollama model manifest mismatch")

print("Ollama model manifest verified.")
VERIFY
fi

echo "Installation complete."
echo "Start the application with:"
echo "docker compose -f compose.yaml -f compose.tts.yaml up -d --pull never"
