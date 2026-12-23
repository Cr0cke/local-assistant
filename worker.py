import re

import ollama

from actions import REGISTRY, get_all_actions
from bus import EventBus
from config import SETTINGS


def _build_action_regex() -> re.Pattern[str] | None:
    keywords = [k.strip() for k in SETTINGS["chat"].get("action_keywords", []) if k.strip()]
    if not keywords:
        return None
    escaped = "|".join(re.escape(k) for k in keywords)
    return re.compile(rf"\b({escaped})\b", re.IGNORECASE)


ACTION_HINT_RE = _build_action_regex()


class BackgroundWorker:
    def __init__(self, bus: EventBus, model: str | None = None):
        self.bus = bus
        self.model = model or SETTINGS["models"]["router"]
        self.keep_alive = SETTINGS["models"]["keep_alive"]
        self.client = ollama.AsyncClient()
        bus.on("user_message", self.on_user_message)
        bus.on("warmup", self.warmup)

    async def warmup(self) -> None:
        await self.client.generate(model=self.model, prompt="", keep_alive=self.keep_alive)

    async def on_user_message(self, text: str) -> None:
        if ACTION_HINT_RE is not None and not ACTION_HINT_RE.search(text):
            await self.bus.emit("actions_done", [])
            return

        res = await self.client.chat(
            model=self.model,
            messages=[
                {
                    "role": "system",
                    "content": "You are a fast tool router. Call a tool ONLY if the user explicitly asks to launch an app, check time, or check system status. Otherwise do not call any tool.",
                },
                {"role": "user", "content": text},
            ],
            tools=get_all_actions(),
            stream=False,
            think=False,
            keep_alive=self.keep_alive,
            options={"temperature": 0.1, "num_ctx": 1024},
        )

        notes: list[str] = []
        for call in res["message"].get("tool_calls") or []:
            fn_name = call["function"]["name"]
            fn_args = call["function"].get("arguments", {})
            func = REGISTRY.get(fn_name)
            try:
                out = str(func(**fn_args)) if func else f"Unknown action: {fn_name}"
            except Exception as exc:  # noqa: BLE001
                out = f"Action error ({fn_name}): {exc}"
            notes.append(f"{fn_name}: {out}")

        await self.bus.emit("actions_done", notes)
