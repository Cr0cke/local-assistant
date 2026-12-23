#!/usr/bin/env bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
KOKORO_DIR="$HOME/.local/share/local-assistant/kokoro"
MODEL_FILE="$KOKORO_DIR/kokoro-v1.0.onnx"
VOICES_FILE="$KOKORO_DIR/voices-v1.0.bin"

BASE_URL="https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1/"

mkdir -p "$KOKORO_DIR"

if [ ! -f "$MODEL_FILE" ]; then
    if [ -f "$SCRIPT_DIR/kokoro/kokoro-v1.0.onnx" ]; then
        cp "$SCRIPT_DIR/kokoro/kokoro-v1.0.onnx" "$MODEL_FILE"
    else
        echo "Lade kokoro-v1.0.onnx herunter..."
        curl -fL -o "$MODEL_FILE" "$BASE_URL/kokoro-v1.0.onnx"
    fi
fi

if [ ! -f "$VOICES_FILE" ]; then
    if [ -f "$SCRIPT_DIR/kokoro/voices-v1.0.bin" ]; then
        cp "$SCRIPT_DIR/kokoro/voices-v1.0.bin" "$VOICES_FILE"
    else
        echo "Lade voices-v1.0.bin herunter..."
        curl -fL -o "$VOICES_FILE" "$BASE_URL/voices-v1.0.bin"
    fi
fi
