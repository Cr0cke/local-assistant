#!/usr/bin/env bash
set -e

if ! systemctl is-active --quiet ollama; then
    echo "Starte ollama.service über systemd..."
    sudo systemctl start ollama
fi
