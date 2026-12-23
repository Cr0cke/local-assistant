from bus import EventBus
from chat import ChatService
from config import SETTINGS
from memory import MemoryService
from speech import SpeechEngine
from ui import AssistantShell
from worker import BackgroundWorker


def main():
    bus = EventBus()
    memory = MemoryService(bus, model=SETTINGS["models"]["router"])
    BackgroundWorker(bus, model=SETTINGS["models"]["router"])
    ChatService(bus, memory, model=SETTINGS["models"]["persona"])
    speech = SpeechEngine(
        voice=SETTINGS["voice"]["blend"],
        speed=SETTINGS["voice"]["speed"],
        lang=SETTINGS["voice"]["lang"],
    )

    app = AssistantShell(bus=bus, on_startup=speech.start)
    app.run()


if __name__ == "__main__":
    main()
