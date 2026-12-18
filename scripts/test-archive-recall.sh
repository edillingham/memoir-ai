#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

docker cp scripts/test-archive-recall.py \
  memoir-webui:/tmp/test-archive-recall.py

python3 - <<'PY' | docker exec -i memoir-webui \
  sh -c 'umask 077; cat > /tmp/memoir-recall-archive.txt'
from pathlib import Path
import json

import sys

with open("/dev/tty", "w") as tty:
    tty.write("Person or search term (blank for all interviews): ")
    tty.flush()

with open("/dev/tty", "r") as tty:
    term = tty.readline().strip().casefold()

latest = {}

for p in Path("archive/interviews").rglob("*.json"):
    if p.parent not in latest or p.stat().st_mtime > latest[p.parent].stat().st_mtime:
        latest[p.parent] = p

conversations = []

for p in latest.values():
    data = json.loads(p.read_text())
    messages = data["active_messages_rendered"]

    if not messages:
        continue

    if term and not any(
        term in msg.get("content", "").casefold()
        for msg in messages
        if msg.get("role") in ("user", "assistant")
    ):
        continue

    conversations.append(messages)

conversations.sort(
    key=lambda messages: messages[0].get("created_at", 0)
)

print(
    f"Selected {len(conversations)} of {len(latest)} interviews.",
    file=sys.stderr,
)

if not conversations:
    sys.exit("No matching interviews found.")

for i, messages in enumerate(conversations, 1):
    print(f"\n=== INTERVIEW {i} ===")

    for msg in messages:
        if msg["role"] in ("user", "assistant"):
            print(f"{msg['role'].upper()}: {msg['content']}")
PY

trap 'docker exec memoir-webui rm -f /tmp/memoir-recall-archive.txt /tmp/test-archive-recall.py' EXIT

docker exec -it \
  -e RECALL_MODEL="${RECALL_MODEL:-hf.co/TrevorJS/gemma-4-12B-it-uncensored-GGUF:Q4_K_M}" \
  memoir-webui sh -c \
  'python3 -u /tmp/test-archive-recall.py < /tmp/memoir-recall-archive.txt'
