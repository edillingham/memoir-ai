#!/usr/bin/env bash

set -euo pipefail

ROOT="$(cd "$(dirname "$(realpath "$0")")/.." && pwd)"
UNIT_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user"

mkdir -p "$UNIT_DIR"

python3 - "$ROOT" "$UNIT_DIR" <<'PY'
import sys
from pathlib import Path

root = Path(sys.argv[1])
destination = Path(sys.argv[2])

service = (root / "systemd/memoir-archive.service").read_text()
service = service.replace(
    "@PROJECT_ROOT@/scripts/memoir_archive.py",
    f'"{root}/scripts/memoir_archive.py"'
)

(destination / "memoir-archive.service").write_text(service)
(destination / "memoir-archive.timer").write_bytes(
    (root / "systemd/memoir-archive.timer").read_bytes()
)
PY

systemctl --user daemon-reload
systemctl --user enable --now memoir-archive.timer
systemctl --user list-timers memoir-archive.timer
