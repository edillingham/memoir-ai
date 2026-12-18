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

base_model = settings.get("OLLAMA_MODEL") or "hf.co/TrevorJS/gemma-4-12B-it-uncensored-GGUF:Q4_K_M"
whisper_model = settings.get("WHISPER_MODEL") or \
    "/app/backend/data/cache/whisper/models/base"

# Authenticate locally.
auth = request("/api/v1/auths/signin", {
    "email": input("Administrator email: "),
    "password": getpass("Administrator password: "),
})

token = auth["token"]

# Install or update the repository-managed recall Filter.
filter_id = "memoir_interview_recall"

function_payload = {
    "id": filter_id,
    "name": "Memoir Interview Recall",
    "content": (
        ROOT / "config/interviewer-recall.py"
    ).read_text(),
    "meta": {
        "description": "Historical context from previous memoir interviews"
    },
}

functions = request("/api/v1/functions/list", token=token)
existing = next(
    (f for f in functions if f["id"] == filter_id),
    None,
)

function_path = f"/api/v1/functions/id/{filter_id}"

if existing is None:
    request("/api/v1/functions/create", function_payload, token)

function = request(function_path, token=token)

if function["content"] != function_payload["content"]:
    function = request(
        function_path + "/update", function_payload, token
    )

if not function["is_active"]:
    function = request(function_path + "/toggle", {}, token)

if function.get("is_global"):
    function = request(function_path + "/toggle/global", {}, token)

print("Memoir recall Filter installed and enabled.")

# Create or update the interviewer.
params = json.loads(
    (ROOT / "config/interviewer-params.json").read_text()
)
params["system"] = (ROOT / "config/interviewer.md").read_text()

models = request("/api/models", token=token)

if any(m["id"] == "memoir-interviewer" for m in models["data"]):
    model = request(
        "/api/v1/models/model?id=memoir-interviewer",
        token=token,
    )

    model["base_model_id"] = base_model
    model["params"].update(params)
    model["params"].pop("think", None)

    filter_ids = model["meta"].get("filterIds") or []
    model["meta"]["filterIds"] = list(
        dict.fromkeys([*filter_ids, filter_id])
    )

    request("/api/v1/models/model/update", model, token)
    print("Memoir Interviewer model, parameters and recall configured.")
else:
    model = request("/api/v1/models/create", {
        "id": "memoir-interviewer",
        "name": "Memoir Interviewer",
        "base_model_id": base_model,
        "meta": {
            "description": "Local AI memoir interviewer",
            "filterIds": [filter_id],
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
    "OPENAI_API_BASE_URL": "http://memoir-tts-adapter:8001/v1",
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
