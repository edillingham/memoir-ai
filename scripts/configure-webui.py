#!/usr/bin/env python3

import json
import subprocess
from getpass import getpass
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError

ROOT = Path(__file__).resolve().parent.parent
BASE_URL = "http://127.0.0.1:3000"


def request(path, payload=None, token=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"

    req = Request(
        BASE_URL + path,
        data=json.dumps(payload).encode() if payload is not None else None,
        headers=headers,
        method="POST" if payload is not None else "GET",
    )

    with urlopen(req, timeout=180) as response:
        return json.load(response)


# Resolve configurable model settings.
environment = subprocess.check_output(
    ["docker", "compose", "-f", "compose.yaml",
     "-f", "compose.tts.yaml", "config", "--environment"],
    cwd=ROOT,
    text=True,
)

settings = dict(
    line.split("=", 1)
    for line in environment.splitlines()
    if "=" in line
)

base_model = settings.get("OLLAMA_MODEL") or "qwen2.5:3b"
whisper_model = settings.get("WHISPER_MODEL") or \
    "/app/backend/data/cache/whisper/models/base"

# Authenticate locally.
auth = request("/api/v1/auths/signin", {
    "email": input("Administrator email: "),
    "password": getpass("Administrator password: "),
})

token = auth["token"]

# Configure the interviewer if it does not already exist.
params = json.loads(
    (ROOT / "config/interviewer-params.json").read_text()
)
params["system"] = (ROOT / "config/interviewer.md").read_text()

models = request("/api/models", token=token)

if any(m["id"] == "memoir-interviewer" for m in models["data"]):
    print("Memoir Interviewer already exists; preserving it.")
else:
    model = request("/api/v1/models/create", {
        "id": "memoir-interviewer",
        "name": "Memoir Interviewer",
        "base_model_id": base_model,
        "meta": {
            "description": "Local AI memoir interviewer",
            "capabilities": json.loads(
                (ROOT / "config/interviewer-capabilities.json").read_text()
            ),
        },
        "params": params,
        "is_active": True,
    }, token)
    print(f"Created {model['name']} using {base_model}.")

# Retrieve existing audio configuration.
audio = request("/api/v1/audio/config", token=token)

# Configure local Whisper.
audio["stt"].update({
    "ENGINE": "",
    "MODEL": "",
    "WHISPER_MODEL": whisper_model,
})

# Configure Pocket TTS through the local adapter.
audio["tts"].update({
    "ENGINE": "openai",
    "OPENAI_API_BASE_URL": "http://memoir-tts-adapter-test:8001/v1",
    "OPENAI_API_KEY": "local",
    "OPENAI_PARAMS": {},
    "MODEL": "tts-1",
    "VOICE": "alloy",
    "SPLIT_ON": "punctuation",
})

# Disable cloud realtime audio.
audio["realtime"]["ENABLED"] = False

request("/api/v1/audio/config/update", audio, token)

print("Local speech recognition configured.")
print("Local speech synthesis configured.")
print("Configuration complete.")
