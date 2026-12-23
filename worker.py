import ollama

from actions import REGISTRY, get_all_actions
from bus import EventBus


class BackgroundWorker:
    def __init__(self, bus: EventBus, model: str = "qwen3:1.7b"):
        self.bus = bus
        self.model = model
        self.client = ollama.AsyncClient()
        bus.on("user_message", self.on_user_message)

    async def on_user_message(self, text: str) -> None:
        res = await self.client.chat(
            model=self.model,
            messages=[
                {
                    "role": "system",
                    "content": "You are a background tool router. Call a tool ONLY if the user explicitly asks to launch an app, check time, or run a safe system check. Otherwise return nothing.",
                },
                {"role": "user", "content": text},
            ],
            tools=get_all_actions(),
            stream=False,
            think=False,
            options={"temperature": 0.1, "num_ctx": 2048},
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
