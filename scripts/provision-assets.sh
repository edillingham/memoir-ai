#!/usr/bin/env bash

set -euo pipefail

cd "$(dirname "$(realpath "$0")")/.."

download() {
    local url="$1"
    local dest="$2"
    local checksum="$3"

    mkdir -p "$(dirname "$dest")"

    if [[ -f "$dest" ]]; then
        if printf '%s  %s\n' "$checksum" "$dest" | sha256sum --check --status; then
            echo "Already verified: $dest"
            return
        fi
        echo "Checksum mismatch for existing file: $dest" >&2
        exit 1
    fi

    echo "Downloading: $dest"
    curl --fail --location --retry 3 \
        --output "${dest}.part" "$url"

    printf '%s  %s\n' "$checksum" "${dest}.part" | sha256sum --check
    mv "${dest}.part" "$dest"
}

# Pocket TTS executable
POCKET_RELEASE="https://github.com/kyutai-labs/pocket-tts/releases/download/v4.0.1"
POCKET_ARCHIVE="pocket-tts-3.3.0-x86_64-unknown-linux-gnu.tar.gz"

download \
    "$POCKET_RELEASE/$POCKET_ARCHIVE" \
    "downloads/pocket-tts/$POCKET_ARCHIVE" \
    "9abff0aa138a804e44052952d8c3bdaae247fb267ca8f4b83fe178897d1a0559"

tar -xzf "downloads/pocket-tts/$POCKET_ARCHIVE" \
    -C downloads/pocket-tts

# Pocket TTS model assets
POCKET_HF="https://huggingface.co/kyutai/pocket-tts-without-voice-cloning/resolve"

download \
    "$POCKET_HF/e7205b6ee50e654a5ea19f0e9df2b0813b05e921/languages/english_2026-09/model.safetensors" \
    "data/pocket-tts/models/model.safetensors" \
    "916ccd2686e9311cb40054893a3c4284393d658825ffc714a276f3e9b152344f"

download \
    "$POCKET_HF/00eac05ed3d16bdc3f6b5d598874019c34a89214/languages/english_2026-09/tokenizer.json" \
    "data/pocket-tts/models/tokenizer.json" \
    "f498428e1eafee50492f7be13dc9bfafcfc12e508cd0eb1b01c92ecd5d8c6687"

download \
    "$POCKET_HF/main/languages/english_2026-10/embeddings/alba.safetensors" \
    "data/pocket-tts/voices/alba.safetensors" \
    "5850f417028fb2bf6de31e5e395e56ee7a21ac0e52ef31aebd4a6a2847d72e9c"

# Pocket TTS configuration
mkdir -p data/pocket-tts/config
cp -n config/pocket-tts/english_2026-09-offline.yaml \
    data/pocket-tts/config/

# Whisper model assets
WHISPER_HF="https://huggingface.co/Systran/faster-whisper-base/resolve/ebe41f70d5b6dfa9166e2c581c45c9c0cfc57b66"
WHISPER_DIR="data/open-webui/cache/whisper/models/base"

download \
    "$WHISPER_HF/config.json" \
    "$WHISPER_DIR/config.json" \
    "56a6d8110d311f19c8f0471e562832c7527f146b567275bfca59fcf7c184da9a"

download \
    "$WHISPER_HF/model.bin" \
    "$WHISPER_DIR/model.bin" \
    "d01c3014881c9c6f3133c182f3d2887eb6ca1c789a7538c5c007196857a0a6a9"

download \
    "$WHISPER_HF/tokenizer.json" \
    "$WHISPER_DIR/tokenizer.json" \
    "fb7b63191e9bb045082c79fd742a3106a12c99513ab30df4a0d47fa6cb6fd0ab"

download \
    "$WHISPER_HF/vocabulary.txt" \
    "$WHISPER_DIR/vocabulary.txt" \
    "34ce3fe1c5041027b3f8d42912270993f986dbc4bb34cf27f951e34a1e453913"

echo "Model asset provisioning complete."
