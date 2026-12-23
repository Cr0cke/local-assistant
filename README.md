# Local Assistant

A fast, event-driven local AI desktop assistant for Arch Linux with real-time neural voice synthesis, always-on background memory, mood/affection tracking, and desktop app control.

## Features

- **Event-Driven Two-Stage Architecture (`bus.py`)**:
  - **Background Router (`qwen3:1.7b`)**: Uses keyword pre-filtering (`worker.py`) to run desktop actions (`actions/`) only when triggered, while `memory.py` silently extracts user facts (`memory.json`) and mood/affection (`state.json`) in the background.
  - **Persona Chat Model (`14B-Qwen2.5-Kunou-v1` / `qwen3:14b`)**: Streams expressive, real-time responses (`chat.py`) with zero tool-calling overhead.
- **Gapless Kokoro TTS (`speech.py`)**:
  - Custom blended voice with punctuation-aware dynamic speed, parallel audio pre-synthesis, and automatic silence trimming over PipeWire (`pw-play`).
  - Strips code blocks, URLs, markdown, emojis, and `*stage actions*` from speech while rendering them cleanly in chat.
- **External TOML Configuration (`settings.toml`)**:
  - Customize system prompts, models, voice blend, speaking speed, sampler parameters, and UI strings without recompiling.
- **Minimal Textual TUI (`ui.py`)**:
  - Animated thinking indicator, input locking during generation, live Markdown rendering, and hotkeys (`Ctrl+L` to clear chat, `Ctrl+M` to mute speech).

---

## Project Structure

```text
local-assistant/
├── main.py                  # Application entrypoint & EventBus wiring
├── bus.py                   # Async pub/sub EventBus
├── config.py                # TOML configuration loader
├── settings.example.toml    # Default configuration template
├── chat.py                  # Streaming persona LLM service
├── memory.py                # Always-on memory, mood/affection & chat logger
├── worker.py                # Keyword-gated background tool router
├── speech.py                # Parallel Kokoro ONNX TTS & PipeWire playback
├── ui.py                    # Minimal Textual TUI
├── ui.tcss                  # TUI styling
├── Makefile                 # Build, install, run, and clean targets
├── run.sh                   # Entrypoint wrapper with pre-flight checks
├── actions/
│   ├── __init__.py          # Auto-discovers @action functions
│   ├── apps.py              # .desktop application launcher
│   └── system.py            # Time & read-only system status tools
└── scripts/
    ├── ensure_voice.sh      # Fetches Kokoro ONNX & voice models if missing
    ├── ensure_ollama.sh     # Ensures ollama.service is active via systemd
    └── ensure_models.sh     # Pulls required Ollama models if missing
```

---

## Quick Start (Arch Linux)

### 1. Install System Dependencies
```fish
sudo pacman -S --needed python ollama pipewire-audio curl nuitka
```

### 2. Build & Install from Source
```fish
git clone https://github.com
cd local-assistant
make install
```
This compiles the standalone `local-assistant` executable with Nuitka and installs it to `~/.local/bin/local-assistant`.

### 3. Run
```fish
./run.sh
```
On first launch, `run.sh` automatically:
1. Downloads `kokoro-v1.0.onnx` and `voices-v1.0.bin` into `~/.local/share/local-assistant/kokoro/`.
2. Starts `ollama.service` via `systemd` if inactive.
3. Pulls `qwen3:1.7b` and `hf.co/mradermacher/14B-Qwen2.5-Kunou-v1-GGUF:Q4_K_M` (falling back to `qwen3:14b` if needed).

---

## Configuration & Data Paths

All user data and settings live under `~/.local/share/local-assistant/`:
- `settings.toml` — Editable configuration (auto-created from `settings.example.toml` on first launch)
- `memory.json` — Automatically extracted user facts and preferences
- `state.json` — Current mood and affection score (`0–100`)
- `chats/` — Timestamped JSON session logs
- `kokoro/` — Local ONNX TTS model and voice embeddings

### Keybindings

| Shortcut | Action |
| :--- | :--- |
| `Enter` | Send message |
| `Ctrl + M` | Stop / mute active speech |
| `Ctrl + L` | Clear chat history on screen |

---

## Window Manager Integration (Hyprland)

```ini
bind = mainMod, A, exec, kitty --class local-assistant -e HOME/Projects/local-ai-assistant/run.sh

windowrule = float, class:^(local-assistant)\$
windowrule = size 900 620, class:^(local-assistant)\(windowrule = center, class:^(local-assistant)\)
```
