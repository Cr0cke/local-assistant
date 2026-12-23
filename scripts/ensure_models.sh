#!/usr/bin/env bash
set -e

ROUTER_MODEL="qwen3:1.7b"
PRIMARY_MODEL="hf.co/mradermacher/14B-Qwen2.5-Kunou-v1-GGUF:Q4_K_M"
FALLBACK_MODEL="qwen3:14b"

INSTALLED=$(ollama list 2>/dev/null | awk 'NR>1 {print $1}')

if ! grep -Fxq "$ROUTER_MODEL" <<< "$INSTALLED"; then
    echo "Background-Modell fehlt – lade $ROUTER_MODEL..."
    ollama pull "$ROUTER_MODEL"
fi

if ! grep -Fxq "$PRIMARY_MODEL" <<< "$INSTALLED"; then
    if ! grep -Fxq "$FALLBACK_MODEL" <<< "$INSTALLED"; then
        echo "Hauptmodell nicht gefunden – lade Fallback ($FALLBACK_MODEL)..."
        ollama pull "$FALLBACK_MODEL"
    fi
fi
