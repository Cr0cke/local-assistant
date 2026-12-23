from collections.abc import Callable
from typing import ClassVar

from textual import events, work
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import VerticalScroll
from textual.timer import Timer
from textual.widgets import Header, Input, Markdown, Static

from bus import EventBus
from config import SETTINGS


class ChatMarkdown(Markdown):
    allow_select: bool = False


class AssistantShell(App):
    CSS_PATH = "ui.tcss"
    TITLE = SETTINGS["ui"]["title"]
    ENABLE_COMMAND_PALETTE = False

    BINDINGS: ClassVar[list[Binding]] = [
        Binding("ctrl+l", "clear_chat", "Clear"),
        Binding("ctrl+m", "stop_speech", "Mute"),
    ]

    def __init__(self, bus: EventBus, on_startup: Callable[[], None] | None = None):
        super().__init__()
        self.bus = bus
        self.on_startup = on_startup

        self._active_bot_widget: ChatMarkdown | None = None
        self._rendered_text = ""
        self._thinking_timer: Timer | None = None
        self._dot_step = 0

        bus.on("token", self._on_token)
        bus.on("reply_done", self._on_reply_done)

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        yield VerticalScroll(id="chat")
        yield Input(placeholder=SETTINGS["ui"]["placeholder"])

    async def on_mount(self):
        self.query_one(Input).focus()
        if self.on_startup:
            self.on_startup()

    def on_key(self, event: events.Key) -> None:
        if event.key in ("slash", "kp_divide", "divide", "kp_slash") or event.character == "/":
            inp = self.query_one(Input)
            if inp.has_focus:
                inp.insert_text_at_cursor("/")
                event.stop()
                event.prevent_default()

    def action_clear_chat(self):
        self.query_one("#chat", VerticalScroll).remove_children()

    def action_stop_speech(self):
        self.call_later(lambda: self.run_worker(self.bus.emit("mute")))

    def _stop_thinking_anim(self) -> None:
        if self._thinking_timer is not None:
            self._thinking_timer.stop()
            self._thinking_timer = None

    async def _tick_thinking(self) -> None:
        if self._active_bot_widget is None or self._rendered_text:
            self._stop_thinking_anim()
            return
        self._dot_step = (self._dot_step % 3) + 1
        dots = "." * self._dot_step
        await self._active_bot_widget.update(dots)
        self.query_one(Input).placeholder = dots

    async def on_input_submitted(self, event: Input.Submitted):
        prompt = event.value.strip()
        if not prompt:
            return

        inp = event.input
        inp.value = ""
        inp.disabled = True
        inp.placeholder = "."

        chat = self.query_one("#chat", VerticalScroll)
        await chat.mount(Static(prompt, classes="user-msg"))

        self._rendered_text = ""
        self._dot_step = 1
        self._active_bot_widget = ChatMarkdown(".", classes="bot-msg")
        await chat.mount(self._active_bot_widget)
        chat.scroll_end(animate=False)

        self._stop_thinking_anim()
        self._thinking_timer = self.set_interval(0.35, self._tick_thinking)

        self._dispatch_prompt(prompt)

    @work(exclusive=True)
    async def _dispatch_prompt(self, prompt: str) -> None:
        await self.bus.emit("user_message", prompt)

    async def _on_token(self, token: str) -> None:
        if self._active_bot_widget is None:
            return
        if not self._rendered_text:
            self._stop_thinking_anim()
        self._rendered_text += token
        await self._active_bot_widget.update(self._rendered_text)
        self.query_one("#chat", VerticalScroll).scroll_end(animate=False)

    async def _on_reply_done(self) -> None:
        self._stop_thinking_anim()
        self._active_bot_widget = None
        inp = self.query_one(Input)
        inp.disabled = False
        inp.placeholder = SETTINGS["ui"]["placeholder"]
        inp.focus()
