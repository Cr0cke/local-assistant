#!/usr/bin/env bash
set -e

chmod +x run.sh scripts/*.sh

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

"$ROOT_DIR/scripts/ensure_voice.sh"
"$ROOT_DIR/scripts/ensure_ollama.sh"
"$ROOT_DIR/scripts/ensure_models.sh"

if [ -x "$HOME/.local/bin/local-assistant" ]; then
    exec "$HOME/.local/bin/local-assistant"
else
    cd "$ROOT_DIR"
    exec ./local-assistant
fi
