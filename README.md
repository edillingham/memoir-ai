# Memoir AI

A self-hosted, offline AI memoir interviewer with local language
generation, speech recognition, speech synthesis, and automatic
conversation archiving.

This project was originally developed for CPU inference and now
uses NVIDIA GPU acceleration for language model inference.
Choose models appropriate for your available hardware.

## Features

- Fully offline operation
- Integrated text-to-speech via PocketTTS
- Integrated speech recognition via Whisper
- Conversation archiving

## Prerequisites

- Linux x86-64
- Docker Engine with Docker Compose
- NVIDIA GPU, compatible drivers, and NVIDIA Container Toolkit
  (remove `gpus: all` from `compose.yaml` for CPU-only operation)
- Bash, curl, Python 3, OpenSSL, tar, and sha256sum
- Internet access during initial provisioning
- Sufficient RAM and disk space for the selected models

## Installation

Optionally copy .env.example to .env and customize the model settings.
If creating .env manually, generate a WEBUI_SECRET_KEY using:

    openssl rand -hex 32

Run:

    ./install.sh

The installer downloads the required assets, provisions the selected
language model, and starts the application.

Open http://127.0.0.1:3000 in your browser. Initial startup may take
several minutes.

Create a local administrator account, then run:

    ./scripts/configure-webui.py

Enter your local administrator credentials when prompted.

Refresh the browser, select Memoir Interviewer, and start a conversation.

## Default Models

- Language model: Gemma 4 12B, third-party abliterated GGUF (Q4_K_M) via Ollama
  - Model identifier: `hf.co/TrevorJS/gemma-4-12B-it-uncensored-GGUF:Q4_K_M`
- Speech recognition: Faster Whisper Base
- Speech synthesis: Pocket TTS English 2026-09
- Voice: Alba

## Interviewer Configuration

The configuration script creates the interviewer and configures
local speech recognition and synthesis.

The interviewer definition is maintained in:

- config/interviewer.md
- config/interviewer-params.json
- config/interviewer-capabilities.json

Existing interviewer definitions are preserved when the script
is rerun. Audio configuration is reapplied.

After installation, interviewer settings can be adjusted through
Open WebUI.

## Changing Models

Models are pulled from [Ollama](https://ollama.com). To download another language model:

    ./pull-model.sh MODEL:TAG

Set `OLLAMA_MODEL` in `.env`, then run:

    python3 scripts/configure-webui.py

The repository-managed configuration is the source of truth. Changes made exclusively in Open WebUI may be overwritten during provisioning.

For alternative speech recognition or synthesis models, provision
compatible local assets and update the corresponding paths in `.env`. See `.env.example` for available settings.

Recreate the containers after changing environment variables:

    ./rebuild-stack.sh

The installer provisions the default speech assets. Alternative
speech assets must currently be provisioned manually.

## Automatic Archiving

Install the user-level systemd archival timer:

    ./scripts/install-archive-timer.sh

This archives conversations every five minutes while the timer
is active. Only conversations associated exclusively with the
`memoir-interviewer` model ID are archived. Conversations using
other model IDs are excluded.

Archives are versioned. After each successful archival run,
conversation archives absent from the Open WebUI database are
moved to archive/deleted-interviews, preserving all revisions.

Quarantined conversations are excluded from the active interview
archive. No archive contents are permanently deleted.

To preview reconciliation without modifying archives:

    python3 scripts/memoir_archive.py --dry-run

Reconciliation refuses to proceed against an empty database when
active archives exist, or when quarantine destinations collide.

After restoring an older database backup, review the reconciliation
dry run before resuming automatic archiving.

To run the reconciliation tests:

    python3 -m unittest discover -s tests -v

To archive conversations manually:

    python3 scripts/memoir_archive.py

Archives are stored in archive/interviews.

Only one automatic archival timer per Linux user is supported.

## Starting and Stopping the Application

    # start
    ./memoir-up.sh

    # stop
    ./memoir-down.sh

## Privacy and Offline Operation

This solution is intended to run offline only during normal use. Model
provisioning requires internet access.

During normal operation, AI services use an internal Docker network.
OpenWebUI is exposed through a localhost-only nginx proxy.

The model download helper temporarily enables internet access for
Ollama and disconnects it when finished.

## Data Preservation

Personal data and generated assets are excluded from Git.

Back up the following separately:

- .env
- data/
- archive/

Recreating containers does not delete these directories.

Do not delete runtime data when updating or rebuilding the application.

# TODO

- Multi-tenancy
- Configurable voices
- Archive post-processing
## Experimental cross-conversation recall

Historical recall is enabled on a trial basis using an abliterated Gemma 4 12B
with a 48K context window. Previous interviews provide conversational
context without external services or additional inference passes.

Recall is useful but not authoritative. Identity attribution errors
and incomplete recollections remain possible.

See [Recall experiment](docs/RECALL-EXPERIMENT.md) for findings,
implementation details, limitations, and future research directions.
