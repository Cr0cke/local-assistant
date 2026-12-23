import re

import ollama

from bus import EventBus
from config import SETTINGS
from memory import MemoryService


class ChatService:
    def __init__(self, bus: EventBus, memory: MemoryService, model: str | None = None):
        self.bus = bus
        self.memory = memory
        self.model = model or SETTINGS["models"]["persona"]
        self.keep_alive = SETTINGS["models"]["keep_alive"]
        self.client = ollama.AsyncClient()
        self.history: list[dict] = memory.load_recent_history(max_messages=SETTINGS["chat"]["history_messages"])

        bus.on("user_message", self._on_user_message)
        bus.on("actions_done", self._on_actions_done)
        bus.on("warmup", self.warmup)

    async def warmup(self) -> None:
        await self.client.generate(model=self.model, prompt="", keep_alive=self.keep_alive)

    async def _on_user_message(self, text: str) -> None:
        self.history.append({"role": "user", "content": text})
        self.memory.save_chat(self.history)

    async def _on_actions_done(self, notes: list[str]) -> None:
        sys_prompt = SETTINGS["prompt"]["system"] + self.memory.build_context()
        if notes:
            sys_prompt += "\n\nBackground actions just executed:\n" + "\n".join(f"- {n}" for n in notes)

        full_reply = ""
        sentence_buf = ""

        stream = await self.client.chat(
            model=self.model,
            messages=[{"role": "system", "content": sys_prompt}, *self.history],
            stream=True,
            keep_alive=self.keep_alive,
            options=SETTINGS["sampler"],
        )
        async for chunk in stream:
            token = chunk["message"].get("content", "")
            if not token:
                continue
            full_reply += token
            sentence_buf += token
            await self.bus.emit("token", token)

            if any(p in sentence_buf for p in (". ", "! ", "? ", "\n")):
                parts = re.split(r"(?<=[.!?\n])\s+", sentence_buf, maxsplit=1)
                if len(parts) == 2:
                    await self.bus.emit("sentence_ready", parts[0])
                    sentence_buf = parts[1]

        if sentence_buf.strip():
            await self.bus.emit("sentence_ready", sentence_buf)

        self.history.append({"role": "assistant", "content": full_reply})
        self.memory.save_chat(self.history)
        await self.bus.emit("reply_done")
