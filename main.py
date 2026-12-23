from bus import EventBus
from chat import ChatService
from memory import MemoryService
from speech import SpeechEngine
from ui import AssistantShell
from worker import BackgroundWorker


def main():
    bus = EventBus()
    memory = MemoryService(bus, model="qwen3:1.7b")
    BackgroundWorker(bus, model="qwen3:1.7b")
    ChatService(bus, memory, model="hf.co/mradermacher/14B-Qwen2.5-Kunou-v1-GGUF:Q4_K_M")

    speech = SpeechEngine(voice="0.48*af_aoede+0.37*am_puck+0.15*am_michael", speed=0.96)
    bus.on("sentence_ready", speech.speak)
    bus.on("mute", speech.clear)

    app = AssistantShell(bus=bus, on_startup=speech.start)
    app.run()


if __name__ == "__main__":
    main()
