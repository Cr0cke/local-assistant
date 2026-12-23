import shutil
import sys
import tomllib
from pathlib import Path

DATA_DIR = Path.home() / ".local" / "share" / "local-assistant"
DATA_DIR.mkdir(parents=True, exist_ok=True)
USER_CONFIG_PATH = DATA_DIR / "settings.toml"


def _get_bundle_dir() -> Path:
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS)  # pyright: ignore[reportAttributeAccessIssue]
    return Path(__file__).resolve().parent


DEFAULT_CONFIG_PATH = _get_bundle_dir() / "settings.example.toml"

DEFAULTS: dict = {
    "models": {
        "persona": "hf.co/mradermacher/14B-Qwen2.5-Kunou-v1-GGUF:Q4_K_M",
        "router": "qwen3:1.7b",
        "keep_alive": "30m",
    },
    "sampler": {
        "temperature": 0.75,
        "min_p": 0.05,
        "repeat_penalty": 1.12,
        "num_ctx": 4096,
    },
    "voice": {
        "blend": "0.48*af_aoede+0.37*am_puck+0.15*am_michael",
        "speed": 0.96,
        "lang": "en-us",
        "silence_pad": 1200,
    },
    "chat": {
        "history_messages": 10,
        "action_keywords": [
            "open",
            "launch",
            "start",
            "run",
            "close",
            "time",
            "date",
            "uptime",
            "disk",
            "ram",
            "cpu",
            "system",
            "status",
            "files",
            "browser",
            "terminal",
            "öffne",
            "starte",
            "uhrzeit",
            "speicher",
        ],
    },
    "ui": {
        "title": "Local Assistant",
        "placeholder": "Schreib etwas...",
    },
    "prompt": {
        "system": "You are a helpful Desktop Assistant",
    },
}


def _format_toml_value(val: object) -> str:
    if isinstance(val, bool):
        return "true" if val else "false"
    if isinstance(val, (int, float)):
        return str(val)
    if isinstance(val, list):
        items = ", ".join(f'"{str(x).replace(chr(34), chr(92) + chr(34))}"' for x in val)
        return f"[{items}]"
    text = str(val)
    if "\n" in text:
        return f'"""\n{text}\n"""'
    escaped = text.replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'


def write_default_toml(target: Path) -> None:
    """Serialize DEFAULTS into a clean TOML file."""
    lines: list[str] = []
    for section, values in DEFAULTS.items():
        lines.append(f"[{section}]")
        for key, val in values.items():
            lines.append(f"{key} = {_format_toml_value(val)}")
        lines.append("")
    target.write_text("\n".join(lines), encoding="utf-8")


def load_settings() -> dict:
    """Load settings from ~/.local/share/local-assistant/settings.toml, creating it if missing."""
    if not USER_CONFIG_PATH.exists():
        if DEFAULT_CONFIG_PATH.exists():
            shutil.copy2(DEFAULT_CONFIG_PATH, USER_CONFIG_PATH)
        else:
            write_default_toml(USER_CONFIG_PATH)

    if USER_CONFIG_PATH.exists():
        try:
            user_data = tomllib.loads(USER_CONFIG_PATH.read_text(encoding="utf-8"))
            return {section: {**DEFAULTS.get(section, {}), **user_data.get(section, {})} for section in DEFAULTS}
        except Exception as exc:  # noqa: BLE001
            print(f"Warning: failed to parse {USER_CONFIG_PATH}: {exc}")

    return DEFAULTS


SETTINGS = load_settings()

if __name__ == "__main__":
    out_path = Path(__file__).resolve().parent / "settings.example.toml"
    write_default_toml(out_path)
    print(f"Wrote default config to {out_path}")
