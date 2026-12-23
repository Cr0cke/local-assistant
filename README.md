# Local Assistant

A fast, event-driven local AI desktop assistant for Arch Linux with real-time neural voice synthesis, automatic background memory, mood/affection tracking, and desktop app control.

## Features

- **Event-Driven Two-Stage Architecture (`bus.py`)**:
  - **Background Router (`qwen3:1.7b`)**: Silently runs in parallel to execute desktop actions (`actions/`) and extract long-term user memories (`memory.json`) and mood/affection state (`state.json`) without polluting the main conversation.
  - **Persona Chat Model (`14B-Qwen2.5-Kunou-v1` / `qwen3:14b`)**: Streams expressive, real-time responses with zero tool-calling overhead.
- **Low-Latency Kokoro TTS (`speech.py`)**:
  - Custom blended voice (`0.48*af_aoede + 0.37*am_puck + 0.15*am_michael`) with punctuation-aware dynamic speaking speed.
  - Parallel pre-synthesis queue and silence trimming for gapless sentence playback over PipeWire (`pw-play`).
  - Automatic sanitization that strips code blocks, URLs, markdown, emojis, and `*stage actions*` from speech while keeping them visible in chat.
- **Minimal Textual TUI (`ui.py`)**:
  - Clean terminal interface featuring animated thinking indicators, input locking during generation, live Markdown rendering, and hotkeys (`Ctrl+L` to clear chat, `Ctrl+M` to mute speech).
- **Standalone Native Binary**:
  - Compiles into a single Linux x86_64 ELF executable via Nuitka and `make`.

---

## Project Structure

```text
local-assistant/
├── main.py                  # Application entrypoint & EventBus wiring
├── bus.py                   # Async pub/sub EventBus
├── chat.py                  # Streaming persona LLM service
├── memory.py                # Always-on memory, mood/affection & chat logger
├── worker.py                # Lightweight background tool router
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

## Requirements (Arch Linux)

- **Hardware**: NVIDIA GPU with 12GB+ VRAM (e.g., RTX 3060) recommended for running the 14B persona model + 1.7B background model simultaneously.
- **System Packages**:
  ```fish
  sudo pacman -S --needed python ollama pipewire-audio curl nuitka
  ```
- **Python Dependencies**:
  - `textual`, `ollama`, `kokoro-onnx`, `onnxruntime`, `sounddevice`, `numpy`

---

## Quick Start

### 1. Build & Install
```fish
git clone https://github.com
cd local-assistant
make install
```
This compiles the native `local-assistant` executable with Nuitka and installs it to `~/.local/bin/local-assistant`.

### 2. Run
```fish
./run.sh
```
On first launch, `run.sh` automatically:
1. Downloads `kokoro-v1.0.onnx` and `voices-v1.0.bin` into `~/.local/share/local-assistant/kokoro/`.
2. Starts `ollama.service` via `systemd` if not already running.
3. Pulls `qwen3:1.7b` and `hf.co/mradermacher/14B-Qwen2.5-Kunou-v1-GGUF:Q4_K_M` (falling back to `qwen3:14b` if unavailable).

---

## Keybindings & Data Paths

| Shortcut | Action |
| :--- | :--- |
| `Enter` | Send message |
| `Ctrl + M` | Stop / mute active speech |
| `Ctrl + L` | Clear chat history on screen |

Persistent user data is stored outside the repository at `~/.local/share/local-assistant/`:
- `memory.json` — Automatically extracted facts and preferences
- `state.json` — Current mood and affection score (`0–100`)
- `chats/` — Timestamped JSON conversation logs
- `kokoro/` — Local ONNX TTS model and voice embeddings

---

## Window Manager Integration (Optional)

### Hyprland (`~/.config/hypr/hyprland.conf`)
```ini
bind = mainMod, A, exec, kitty --class local-assistant -e HOME/Projects/local-ai-assistant/run.sh

windowrule = float, class:^(local-assistant)\$
windowrule = size 900 620, class:^(local-assistant)\(windowrule = center, class:^(local-assistant)\)
```
