import datetime
import json
from pathlib import Path

import ollama

from bus import EventBus
from config import SETTINGS

DATA_DIR = Path.home() / ".local" / "share" / "local-assistant"
DATA_DIR.mkdir(parents=True, exist_ok=True)
MEMORY_PATH = DATA_DIR / "memory.json"
STATE_PATH = DATA_DIR / "state.json"
CHATS_DIR = DATA_DIR / "chats"
CHATS_DIR.mkdir(parents=True, exist_ok=True)

DEFAULT_STATE = {"mood": "playful", "affection": 35}

EXTRACTOR_PROMPT = """You extract facts about the user and track mood from a single user message.
Respond ONLY with valid JSON matching this exact structure:
{
  "save": {"fact_key": "fact_value"},
  "forget": [],
  "mood": "playful",
  "affection_delta": 0
}

Example 1:
User message: "I live in Germany and I love Arch Linux"
Output: {"save": {"country": "Germany", "os": "Arch Linux"}, "forget": [], "mood": "happy", "affection_delta": 1}

Example 2:
User message: "You are really cute haha"
Output: {"save": {}, "forget": [], "mood": "flustered", "affection_delta": 3}

Example 3:
User message: "What time is it?"
Output: {"save": {}, "forget": [], "mood": "playful", "affection_delta": 0}
"""


class MemoryService:
    def __init__(self, bus: EventBus, model: str = "qwen3:1.7b"):
        self.bus = bus
        self.model = model
        self.client = ollama.AsyncClient()
        stamp = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        self.session_file = CHATS_DIR / f"{stamp}.json"

        # Ensure initial files exist on disk immediately
        if not MEMORY_PATH.exists():
            MEMORY_PATH.write_text("{}\n", encoding="utf-8")
        if not STATE_PATH.exists():
            STATE_PATH.write_text(json.dumps(DEFAULT_STATE, indent=2) + "\n", encoding="utf-8")

        bus.on("user_message", self.on_user_message)
        bus.on("history_updated", self.save_chat)

    def _log_error(self, msg: str) -> None:
        print(f"[{datetime.datetime.now().isoformat()}] {msg}\n")

    def load_memories(self) -> dict[str, str]:
        if not MEMORY_PATH.exists():
            return {}
        try:
            return json.loads(MEMORY_PATH.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return {}

    def load_state(self) -> dict:
        if not STATE_PATH.exists():
            return DEFAULT_STATE.copy()
        try:
            return {**DEFAULT_STATE, **json.loads(STATE_PATH.read_text(encoding="utf-8"))}
        except (json.JSONDecodeError, OSError):
            return DEFAULT_STATE.copy()

    def build_context(self) -> str:
        state = self.load_state()
        aff, mood = state["affection"], state["mood"]
        stage = (
            "guarded and slightly pouty"
            if aff < 25
            else "friendly, teasing, secretly crushing"
            if aff < 50
            else "noticeably fond and easily flustered"
            if aff < 75
            else "deeply fond, super attentive, stubbornly deflecting romantic talk"
        )
        ctx = f"\n\nCurrent internal state:\n- Mood: {mood}\n- Affection: {aff}/100 ({stage})"
        memories = self.load_memories()
        if memories:
            ctx += "\n\nKnown facts about the user:\n" + "\n".join(f"- {k}: {v}" for k, v in memories.items())
        return ctx

    def load_recent_history(self, max_messages: int = 10) -> list[dict]:
        for chat_file in sorted(CHATS_DIR.glob("*.json"), reverse=True):
            try:
                msgs = json.loads(chat_file.read_text(encoding="utf-8"))
                clean = [
                    {"role": m["role"], "content": m["content"]}
                    for m in msgs
                    if m.get("role") in ("user", "assistant") and m.get("content")
                ]
                if clean:
                    return clean[-max_messages:]
            except (json.JSONDecodeError, OSError):
                continue
        return []

    def save_chat(self, history: list[dict]) -> None:
        try:
            CHATS_DIR.mkdir(parents=True, exist_ok=True)
            self.session_file.write_text(
                json.dumps(history, indent=2, ensure_ascii=False, default=str) + "\n",
                encoding="utf-8",
            )
        except Exception as exc:  # noqa: BLE001
            self._log_error(f"save_chat failed: {exc!r}")

    async def on_user_message(self, text: str) -> None:
        try:
            res = await self.client.chat(
                model=self.model,
                messages=[
                    {"role": "system", "content": EXTRACTOR_PROMPT},
                    {
                        "role": "user",
                        "content": f"Existing memories: {json.dumps(self.load_memories(), ensure_ascii=False)}\nUser message: {text}",
                    },
                ],
                format="json",
                stream=False,
                keep_alive=SETTINGS["models"]["keep_alive"],
                think=False,
                options={"temperature": 0.1, "num_ctx": 2048},
            )
            raw = res["message"]["content"]
            data = json.loads(raw)

            # Accept "save" or fallback keys if the small model used "memories"/"facts"
            updates = data.get("save") or data.get("memories") or data.get("facts") or {}
            if isinstance(updates, dict) and updates:
                mem = self.load_memories()
                for k, v in updates.items():
                    ck = str(k).strip().lower().replace(" ", "_")
                    if ck and v is not None and str(v).strip():
                        mem[ck] = str(v).strip()
                MEMORY_PATH.write_text(json.dumps(mem, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

            forget_keys = data.get("forget") or []
            if isinstance(forget_keys, list) and forget_keys:
                mem = self.load_memories()
                for k in forget_keys:
                    mem.pop(str(k).strip().lower().replace(" ", "_"), None)
                MEMORY_PATH.write_text(json.dumps(mem, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

            state = self.load_state()
            if data.get("mood"):
                state["mood"] = str(data["mood"]).strip().lower()
            delta = max(-5, min(5, int(data.get("affection_delta", 0))))
            state["affection"] = max(0, min(100, int(state["affection"]) + delta))
            STATE_PATH.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

        except Exception as exc:  # noqa: BLE001
            self._log_error(f"on_user_message failed: {exc!r}")
