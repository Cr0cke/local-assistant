import asyncio
import io
import re
import shutil
import subprocess
import wave
from collections.abc import Callable
from pathlib import Path

import numpy as np
import sounddevice as sd
from kokoro_onnx import Kokoro

MODELS_DIR = Path.home() / ".local" / "share" / "local-assistant" / "kokoro"
MODEL_PATH = MODELS_DIR / "kokoro-v1.0.onnx"
VOICES_PATH = MODELS_DIR / "voices-v1.0.bin"

URL_RE = re.compile(r"https?://\S+|www\.\S+")
MD_LINK_RE = re.compile(r"\[([^\]]+)\]\([^)]+\)")
CODE_BLOCK_RE = re.compile(r"```.*?```", re.DOTALL)
INLINE_CODE_RE = re.compile(r"`([^`]+)`")
STAGE_ACTION_RE = re.compile(r"(?<!\*)\*[^*\n]+\*(?!\*)")
ALLOWED_TTS_CHARS_RE = re.compile(r"[^\w\s.,!?'\"\-—:;()äöüÄÖÜß]")


class SpeechEngine:
    def __init__(
        self,
        voice: str = "af_heart",
        speed: float = 1.05,
        lang: str = "en-us",
        on_error: Callable[[str], None] | None = None,
    ):
        self.kokoro = Kokoro(str(MODEL_PATH), str(VOICES_PATH))

        if isinstance(voice, str) and "+" in voice:
            parts = [p.strip().split("*") for p in voice.split("+")]
            self.voice = sum(float(w) * self.kokoro.get_voice_style(name.strip()) for w, name in parts)
        else:
            self.voice = voice

        self.speed = float(speed)
        self.lang = lang
        self.on_error = on_error
        self.queue: asyncio.Queue[str] = asyncio.Queue()
        self._audio_queue: asyncio.Queue[tuple[bytes, np.ndarray, int]] = asyncio.Queue(maxsize=4)
        self._tasks: list[asyncio.Task] = []
        self._proc: subprocess.Popen | None = None

    def start(self) -> None:
        if not self._tasks or any(t.done() for t in self._tasks):
            self._tasks = [
                asyncio.create_task(self._synth_worker()),
                asyncio.create_task(self._play_worker()),
            ]

    async def speak(self, sentence: str) -> None:
        clean = self._clean_for_tts(sentence)
        # Skip fragments that have no actual letters/numbers (e.g., "..." or "---")
        if clean and re.search(r"[a-zA-Z0-9äöüÄÖÜß]", clean):
            await self.queue.put(clean)

    def clear(self) -> None:
        for q in (self.queue, self._audio_queue):
            while not q.empty():
                try:
                    q.get_nowait()
                    q.task_done()
                except asyncio.QueueEmpty:
                    break
        if self._proc and self._proc.poll() is None:
            self._proc.terminate()
        try:
            sd.stop()
        except Exception:  # noqa: BLE001
            print("Error clearing audio output")

    def _clean_for_tts(self, text: str) -> str:
        """Strip code, URLs, *stage actions*, emojis, and formatting while keeping chat text intact."""
        text = CODE_BLOCK_RE.sub(" code block ", text)
        text = MD_LINK_RE.sub(r"\1", text)
        text = URL_RE.sub("", text)
        text = INLINE_CODE_RE.sub(r"\1", text)
        text = STAGE_ACTION_RE.sub("", text)
        text = re.sub(r"[*_~#>|]", "", text)
        text = ALLOWED_TTS_CHARS_RE.sub("", text)
        text = re.sub(r"\s+", " ", text).strip()
        return text

    def _trim_silence(self, samples: np.ndarray, threshold: float = 0.005, pad: int = 1200) -> np.ndarray:
        """Trim Kokoro's leading/trailing dead air while keeping a 50ms breath (1200 samples @ 24kHz)."""
        non_silent = np.flatnonzero(np.abs(samples) > threshold)
        if non_silent.size == 0:
            return samples
        start = max(0, int(non_silent[0]) - pad)
        end = min(samples.size, int(non_silent[-1]) + pad)
        return samples[start:end]

    def _encode_wav(self, samples: np.ndarray, rate: int) -> bytes:
        trimmed = self._trim_silence(samples)
        pcm16 = np.clip(trimmed * 32767, -32768, 32767).astype(np.int16).tobytes()
        buf = io.BytesIO()
        with wave.open(buf, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(rate)
            wf.writeframes(pcm16)
        return buf.getvalue()

    def _play_interruptible(self, wav_bytes: bytes, samples: np.ndarray, rate: int) -> None:
        if shutil.which("pw-play"):
            self._proc = subprocess.Popen(
                ["pw-play", "-"],
                stdin=subprocess.PIPE,
            )
            self._proc.communicate(input=wav_bytes)
        else:
            sd.play(samples, rate, device=8)
            sd.wait()

    async def _synth_worker(self) -> None:
        while True:
            sentence = await self.queue.get()
            try:
                samples, rate = await asyncio.to_thread(
                    self.kokoro.create,
                    sentence,
                    voice=self.voice,  # pyright: ignore[reportArgumentType]
                    speed=self._dynamic_speed(sentence),
                    lang=self.lang,
                )
                wav_bytes = await asyncio.to_thread(self._encode_wav, samples, rate)
                await self._audio_queue.put((wav_bytes, samples, rate))
            except Exception as exc:  # noqa: BLE001
                msg = f"Speech synth error: {exc}"
                print(msg)
                if self.on_error:
                    self.on_error(msg)
            finally:
                self.queue.task_done()

    async def _play_worker(self) -> None:
        while True:
            wav_bytes, samples, rate = await self._audio_queue.get()
            try:
                await asyncio.to_thread(self._play_interruptible, wav_bytes, samples, rate)
            except Exception as exc:  # noqa: BLE001
                msg = f"Speech play error: {exc}"
                print(msg)
                if self.on_error:
                    self.on_error(msg)
            finally:
                self._audio_queue.task_done()

    def _dynamic_speed(self, sentence: str) -> float:
        """Adjust speaking cadence slightly based on punctuation for more expressive delivery."""
        if sentence.endswith("!"):
            return min(self.speed * 1.05, 1.15)  # Slightly faster & brighter on excitement
        if sentence.endswith(("?", "...", "-", "—")):
            return max(self.speed * 0.94, 0.85)  # Slightly softer/slower on questions or trailing thoughts
        return self.speed


if __name__ == "__main__":

    async def _test():
        engine = SpeechEngine(on_error=print)
        engine.start()
        await engine.speak("PipeWire speech is working on Arch Linux.")
        await engine.speak("And the second sentence follows right away.")
        await asyncio.sleep(0.1)
        await engine.queue.join()
        await engine._audio_queue.join()

    asyncio.run(_test())
