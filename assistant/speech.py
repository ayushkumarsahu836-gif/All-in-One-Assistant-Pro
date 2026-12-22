"""Spoken output.

The voice runs on its own thread so the prompt never freezes while the
assistant is talking. If no voice can be found the assistant keeps working
with text only, and says so once in the log.
"""
from __future__ import annotations

import os
import queue
import re
import shutil
import subprocess
import tempfile
import threading
import wave
from typing import List, Optional, Tuple

from . import proc
from . import winutil


def clean(text: str) -> str:
    """Collapse whitespace so the voice does not pause on layout."""
    return re.sub(r"\s+", " ", (text or "")).strip()


class Backend:
    """A way of speaking. Subclasses set name and available."""

    name = "none"
    available = False

    def speak(self, text: str) -> None:  # pragma: no cover - overridden
        raise NotImplementedError

    def stop(self) -> None:
        return None

    def apply(self, rate: Optional[int] = None, volume: Optional[int] = None,
              voice: Optional[str] = None) -> bool:
        """Change a setting on a voice that is already running."""
        return False


class NullBackend(Backend):
    name = "none"
    available = False


class PowerShellBackend(Backend):
    """The Windows System.Speech voice, used through PowerShell."""

    name = "windows-powershell"

    def __init__(self, rate: int = 0, volume: int = 100, voice: str = "") -> None:
        self.rate = rate
        self.volume = volume
        self.voice = voice
        self.available = winutil.is_windows()

    def speak(self, text: str) -> None:
        if not winutil.speak_with_powershell(text, self.rate, self.volume, self.voice):
            raise RuntimeError("the Windows voice did not finish")

    def apply(self, rate: Optional[int] = None, volume: Optional[int] = None,
              voice: Optional[str] = None) -> bool:
        if rate is not None:
            self.rate = int(rate)
        if volume is not None:
            self.volume = int(volume)
        if voice is not None:
            self.voice = voice
        return True


class Pyttsx3Backend(Backend):
    """pyttsx3, if the user installed it."""

    name = "pyttsx3"

    def __init__(self, rate: int = 0, volume: int = 100, voice: str = "") -> None:
        self._engine = None
        try:
            import pyttsx3  # type: ignore

            engine = pyttsx3.init()
            engine.setProperty("rate", max(80, 175 + rate * 15))
            engine.setProperty("volume", max(0, min(1.0, volume / 100)))
            if voice:
                for item in engine.getProperty("voices") or []:
                    if str(getattr(item, "name", "")) == voice:
                        engine.setProperty("voice", item.id)
                        break
            self._engine = engine
            self.available = True
        except Exception:
            self.available = False

    def speak(self, text: str) -> None:
        if self._engine is None:
            raise RuntimeError("pyttsx3 is not ready")
        self._engine.say(text)
        self._engine.runAndWait()

    def stop(self) -> None:
        try:
            if self._engine is not None:
                self._engine.stop()
        except Exception:
            pass


class KokoroBackend(Backend):
    """Kokoro, an open source voice that runs on this computer.

    The package and its model files are not installed on the machine this was
    written on, so this backend has never been run. Everything about it fails
    safe: if the package, the model files or the sound player are missing, it
    reports itself unavailable with the reason, and the assistant falls back to
    another voice instead of going quiet.
    """

    name = "kokoro"

    def __init__(self, rate: int = 0, volume: int = 100, voice: str = "",
                 model_path: str = "", voices_path: str = "") -> None:
        self.rate = int(rate)
        self.volume = int(volume)
        self.voice = voice or ""
        self._engine = None
        self.available = False
        self.problem = ""
        if not (model_path and voices_path):
            self.problem = "no Kokoro model files are set (kokoro_model and kokoro_voices)"
            return
        if not (os.path.exists(model_path) and os.path.exists(voices_path)):
            self.problem = "the Kokoro model files were not found"
            return
        try:
            import kokoro_onnx  # type: ignore

            self._engine = kokoro_onnx.Kokoro(model_path, voices_path)
            self.available = True
        except Exception as exc:  # a package that is missing or has changed
            self.problem = "Kokoro could not start: " + str(exc)

    def speak(self, text: str) -> None:
        if self._engine is None:
            raise RuntimeError("Kokoro is not ready")
        speed = max(0.5, min(2.0, 1.0 + self.rate * 0.05))
        samples, sample_rate = self._engine.create(
            text, voice=self.voice or "af_sarah", speed=speed, lang="en-us"
        )
        play_samples(samples, sample_rate, self.volume)


class CommandBackend(Backend):
    """A voice that comes from a program already on this machine.

    Nothing is downloaded and nothing is installed: if the program is on the
    path, it is used, and if it is not, this engine says why and the assistant
    tries the next one. The text is handed over as an argument or on standard
    input, never through a shell, so nothing in the sentence can be read as a
    command.
    """

    def __init__(self, name: str, program: str, args: List[str],
                 use_stdin: bool = False, rate: int = 0, volume: int = 100,
                 voice: str = "", timeout: float = 600.0) -> None:
        self.name = name
        self.program = program
        self.args = list(args)
        self.use_stdin = use_stdin
        self.rate = int(rate)
        self.volume = int(volume)
        self.voice = voice or ""
        self.timeout = float(timeout)
        self.path = shutil.which(program) or ""
        self.available = bool(self.path)
        self.problem = "" if self.available else "no " + program + " program was found on this machine"

    def command(self, text: str = "") -> List[str]:
        parts = [self.path] + list(self.args)
        if not self.use_stdin:
            parts.append(text)
        return parts

    def speak(self, text: str) -> None:
        if not self.available:
            raise RuntimeError(self.problem)
        try:
            done = proc.run(
                self.command(text),
                input=text if self.use_stdin else None,
                capture_output=True,
                text=True,
                timeout=self.timeout,
            )
        except subprocess.TimeoutExpired:
            raise RuntimeError(self.program + " did not finish in time")
        if done.returncode != 0:
            reason = (done.stderr or done.stdout or "").strip().splitlines()
            raise RuntimeError(
                self.program + " exited with " + str(done.returncode)
                + (": " + reason[0] if reason else "")
            )

    def apply(self, rate: Optional[int] = None, volume: Optional[int] = None,
              voice: Optional[str] = None) -> bool:
        if rate is not None:
            self.rate = int(rate)
        if volume is not None:
            self.volume = int(volume)
        if voice is not None:
            self.voice = voice
        return False


def espeak_backend(name: str, program: str, rate: int, volume: int, voice: str) -> CommandBackend:
    args = ["--stdin", "-s", str(max(80, 175 + int(rate) * 15)), "-a", str(max(0, min(200, int(volume) * 2)))]
    if voice:
        args += ["-v", voice]
    return CommandBackend(name, program, args, use_stdin=True, rate=rate, volume=volume, voice=voice)


def piper_backend(binary: str, model: str, rate: int, volume: int) -> Optional[Backend]:
    """Piper, a neural voice that runs here from a model file the person has."""
    if not (binary and model):
        backend = CommandBackend("piper", binary or "piper", [])
        backend.problem = "no Piper program and voice file are set (piper_binary and piper_model)"
        return backend
    return PiperBackend(binary, model, rate, volume)


class PiperBackend(Backend):
    """Piper writes a WAV file from text, and this plays it."""

    name = "piper"

    def __init__(self, binary: str, model: str, rate: int = 0, volume: int = 100) -> None:
        self.rate = int(rate)
        self.volume = int(volume)
        self.model = model
        self.path = shutil.which(binary) or (binary if os.path.exists(binary) else "")
        self.available = False
        self.problem = ""
        if not self.path:
            self.problem = "no Piper program was found at " + binary
            return
        if not os.path.exists(model):
            self.problem = "the Piper voice file was not found at " + model
            return
        self.available = True

    def speak(self, text: str) -> None:
        if not self.available:
            raise RuntimeError(self.problem)
        handle, path = tempfile.mkstemp(suffix=".wav", prefix="assistant-piper-")
        os.close(handle)
        try:
            args = [self.path, "--model", self.model, "--output_file", path]
            length = max(0.5, min(2.0, 1.0 + self.rate * 0.05))
            args += ["--length_scale", str(round(1.0 / length, 3))]
            done = proc.run(args, input=text, capture_output=True, text=True, timeout=600)
            if done.returncode != 0:
                raise RuntimeError("Piper exited with " + str(done.returncode))
            play_wav(path, self.volume)
        finally:
            try:
                os.unlink(path)
            except OSError:
                pass


class CoquiBackend(Backend):
    """Coqui TTS, the open source text-to-speech library, if it is installed.

    The package and its model files are not part of this project and are never
    downloaded by the assistant. Without both, this engine says why and the
    assistant falls back to another voice.
    """

    name = "coqui"

    def __init__(self, rate: int = 0, volume: int = 100, model: str = "") -> None:
        self.rate = int(rate)
        self.volume = int(volume)
        self.model = (model or "").strip()
        self._engine = None
        self.available = False
        self.problem = ""
        if not self.model:
            self.problem = "no Coqui model is set (coqui_model)"
            return
        try:
            from TTS.api import TTS  # type: ignore

            self._engine = TTS(self.model)
            self.available = True
        except Exception as exc:
            self.problem = "the TTS package is not installed, or the model would not load: " + str(exc)

    def speak(self, text: str) -> None:
        if self._engine is None:
            raise RuntimeError(self.problem or "Coqui is not ready")
        handle, path = tempfile.mkstemp(suffix=".wav", prefix="assistant-coqui-")
        os.close(handle)
        try:
            speed = max(0.5, min(2.0, 1.0 + self.rate * 0.05))
            self._engine.tts_to_file(text=text, file_path=path, speed=speed)
            play_wav(path, self.volume)
        finally:
            try:
                os.unlink(path)
            except OSError:
                pass


class PicoBackend(Backend):
    """pico2wave writes a WAV file from text, and this plays it."""

    name = "pico2wave"

    def __init__(self, rate: int = 0, volume: int = 100, voice: str = "") -> None:
        self.rate = int(rate)
        self.volume = int(volume)
        self.voice = voice or "en-US"
        self.path = shutil.which("pico2wave") or ""
        self.available = bool(self.path)
        self.problem = "" if self.available else "no pico2wave program was found on this machine"

    def speak(self, text: str) -> None:
        if not self.available:
            raise RuntimeError(self.problem)
        handle, path = tempfile.mkstemp(suffix=".wav", prefix="assistant-pico-")
        os.close(handle)
        try:
            done = proc.run(
                [self.path, "-l", self.voice, "-w", path, text],
                capture_output=True, text=True, timeout=600,
            )
            if done.returncode != 0:
                raise RuntimeError("pico2wave exited with " + str(done.returncode))
            play_wav(path, self.volume)
        finally:
            try:
                os.unlink(path)
            except OSError:
                pass


class F5TTSBackend(Backend):
    """F5-TTS, an MIT licensed open model, if it is installed.

    Its own repository is https://github.com/SWivid/F5-TTS. The package, PyTorch
    and the weights are not part of this project and are never downloaded by the
    assistant; without them this engine says why and another voice is used.
    """

    name = "f5tts"

    def __init__(self, rate: int = 0, volume: int = 100, model: str = "") -> None:
        self.rate = int(rate)
        self.volume = int(volume)
        self.model = (model or "").strip()
        self._engine = None
        self.available = False
        self.problem = ""
        if not self.model:
            self.problem = "no F5-TTS model is set (f5tts_model)"
            return
        try:
            from f5_tts.api import F5TTS  # type: ignore

            self._engine = F5TTS(model=self.model)
            self.available = True
        except Exception as exc:
            self.problem = ("the f5-tts package and its weights are not installed, "
                            "or the model would not load: " + str(exc))

    def speak(self, text: str) -> None:
        if self._engine is None:
            raise RuntimeError(self.problem or "F5-TTS is not ready")
        handle, path = tempfile.mkstemp(suffix=".wav", prefix="assistant-f5tts-")
        os.close(handle)
        try:
            self._engine.infer(ref_file=None, ref_text=None, gen_text=text, file_wave=path)
            play_wav(path, self.volume)
        finally:
            try:
                os.unlink(path)
            except OSError:
                pass


class QwenTTSBackend(Backend):
    """Qwen's own voice, through Alibaba's speech service, with the person's key.

    This is the one Qwen voice that works on a small laptop: the model runs at
    Alibaba, the words go there, a WAV file comes back, and it is played here.
    It needs a key of the person's own (qwen_tts_key) and nothing else.
    """

    name = "qwen-tts"
    ENDPOINT = ("https://dashscope-intl.aliyuncs.com/api/v1/services/"
                "aigc/multimodal-generation/generation")

    def __init__(self, rate: int = 0, volume: int = 100, key: str = "",
                 model: str = "", voice: str = "") -> None:
        self.rate = int(rate)
        self.volume = int(volume)
        self.key = (key or "").strip()
        self.model = (model or "qwen-tts").strip()
        self.voice = (voice or "Cherry").strip()
        self.available = False
        self.problem = ""
        if not self.key:
            self.problem = ("no key is set for Qwen TTS (qwen_tts_key); make one at "
                            "https://bailian.console.alibabacloud.com/ and set it with: "
                            "settings set qwen_tts_key YOUR_KEY")
            return
        self.available = True

    def speak(self, text: str) -> None:
        if not self.available:
            raise RuntimeError(self.problem)
        import json
        import urllib.request

        body = json.dumps({
            "model": self.model,
            "input": {"text": text, "voice": self.voice},
        }).encode("utf-8")
        request = urllib.request.Request(
            self.ENDPOINT, data=body,
            headers={"Authorization": "Bearer " + self.key,
                     "Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                answer = json.loads(response.read().decode("utf-8", "replace"))
        except Exception as exc:
            raise RuntimeError("Qwen TTS did not answer: " + str(exc)) from None
        address = _audio_address(answer)
        if not address:
            raise RuntimeError("Qwen TTS answered without a sound file")
        handle, path = tempfile.mkstemp(suffix=".wav", prefix="assistant-qwen-")
        os.close(handle)
        try:
            urllib.request.urlretrieve(address, path)
            play_wav(path, self.volume)
        finally:
            try:
                os.unlink(path)
            except OSError:
                pass


def _audio_address(answer) -> str:
    """The URL of the sound in a Qwen TTS answer, wherever it sits."""
    if not isinstance(answer, dict):
        return ""
    output = answer.get("output")
    if isinstance(output, dict):
        audio = output.get("audio")
        if isinstance(audio, dict) and audio.get("url"):
            return str(audio["url"])
        if isinstance(audio, str) and audio.startswith("http"):
            return audio
    for key in ("audio_url", "url"):
        value = answer.get(key)
        if isinstance(value, str) and value.startswith("http"):
            return value
    return ""


class CosyVoiceBackend(Backend):
    """CosyVoice, Alibaba's open voice model, when it is installed here.

    The package and its weights are not part of this project and are never
    downloaded by the assistant; without them this engine says why and another
    voice is used. CosyVoice speaks Chinese, English, Japanese and Korean, and
    can copy a voice from a short sample.
    """

    name = "cosyvoice"

    def __init__(self, rate: int = 0, volume: int = 100, model: str = "") -> None:
        self.rate = int(rate)
        self.volume = int(volume)
        self.model = (model or "").strip()
        self._engine = None
        self.available = False
        self.problem = ""
        if not self.model:
            self.problem = "no CosyVoice model folder is set (cosyvoice_model)"
            return
        try:
            from cosyvoice.cli.cosyvoice import CosyVoice  # type: ignore

            self._engine = CosyVoice(self.model)
            self.available = True
        except Exception as exc:
            self.problem = ("the CosyVoice package and its weights are not installed, or the "
                            "model folder would not load: " + str(exc))

    def speak(self, text: str) -> None:
        if self._engine is None:
            raise RuntimeError(self.problem or "CosyVoice is not ready")
        parts = []
        for piece in self._engine.inference_sft(text, "中文女", stream=False):
            audio = piece.get("tts_speech") if isinstance(piece, dict) else None
            if audio is not None:
                parts.append(audio)
        if not parts:
            raise RuntimeError("CosyVoice made no sound")
        import torch  # type: ignore

        wave = torch.cat(parts, dim=1).squeeze(0)
        handle, path = tempfile.mkstemp(suffix=".wav", prefix="assistant-cosyvoice-")
        os.close(handle)
        try:
            import torchaudio  # type: ignore

            torchaudio.save(path, wave.unsqueeze(0), self._engine.sample_rate)
            play_wav(path, self.volume)
        finally:
            try:
                os.unlink(path)
            except OSError:
                pass


class BarkBackend(Backend):
    """Bark, an open model that laughs, pauses and speaks many languages.

    The package and its weights are not part of this project and are never
    downloaded by the assistant. It is slow and wants a GPU for a conversation,
    so it is an option, not the default.
    """

    name = "bark"

    def __init__(self, rate: int = 0, volume: int = 100, voice: str = "") -> None:
        self.rate = int(rate)
        self.volume = int(volume)
        self.voice = (voice or "").strip()
        self._bark = None
        self.available = False
        self.problem = ""
        try:
            import bark  # type: ignore

            self._bark = bark
            self.available = True
        except Exception as exc:
            self.problem = ("the bark package and its weights are not installed: "
                            + str(exc) + ". It needs PyTorch, about 5 GB of weights and, "
                            "for a conversation, a GPU")

    def speak(self, text: str) -> None:
        if self._bark is None:
            raise RuntimeError(self.problem or "Bark is not ready")
        import numpy  # type: ignore
        import scipy.io.wavfile  # type: ignore

        pieces = self._bark.generate_audio(text)
        first = pieces[0]
        sound = first.numpy() if hasattr(first, "numpy") else numpy.array(first)
        handle, path = tempfile.mkstemp(suffix=".wav", prefix="assistant-bark-")
        os.close(handle)
        try:
            scipy.io.wavfile.write(path, 24000, sound)
            play_wav(path, self.volume)
        finally:
            try:
                os.unlink(path)
            except OSError:
                pass


class MeloTTSBackend(Backend):
    """MeloTTS: fast on a CPU, and it speaks several languages."""

    name = "melotts"

    def __init__(self, rate: int = 0, volume: int = 100, language: str = "EN") -> None:
        self.rate = int(rate)
        self.volume = int(volume)
        self.language = (language or "EN").strip().upper()
        self._model = None
        self.available = False
        self.problem = ""
        try:
            from melo.api import TTS  # type: ignore

            self._model = TTS(language=self.language, device="auto")
            self.available = True
        except Exception as exc:
            self.problem = ("the MeloTTS package and its weights are not installed: "
                            + str(exc) + ". It needs PyTorch and about 1 GB of weights")

    def speak(self, text: str) -> None:
        if self._model is None:
            raise RuntimeError(self.problem or "MeloTTS is not ready")
        speaker = list(self._model.hps.data.spk2id.values())[0]
        handle, path = tempfile.mkstemp(suffix=".wav", prefix="assistant-melo-")
        os.close(handle)
        try:
            self._model.tts_to_file(text, speaker, path, speed=1.0)
            play_wav(path, self.volume)
        finally:
            try:
                os.unlink(path)
            except OSError:
                pass


class StyleTTS2Backend(Backend):
    """StyleTTS2, loaded from its own folder, with a reference voice."""

    name = "styletts2"

    def __init__(self, rate: int = 0, volume: int = 100, model: str = "",
                 sample: str = "") -> None:
        self.rate = int(rate)
        self.volume = int(volume)
        self.model = (model or "").strip()
        self.sample = (sample or "").strip()
        self._engine = None
        self.available = False
        self.problem = ""
        if not self.model:
            self.problem = "no StyleTTS2 folder is set (styletts2_model)"
            return
        if not self.sample:
            self.problem = "no reference voice file is set (styletts2_sample)"
            return
        try:
            import sys as _sys

            if self.model not in _sys.path:
                _sys.path.insert(0, self.model)
            from Models import build_model  # type: ignore

            self._engine = build_model
            self.available = True
        except Exception as exc:
            self.problem = ("the StyleTTS2 code and its weights were not found in "
                            + self.model + ": " + str(exc))

    def speak(self, text: str) -> None:
        if self._engine is None:
            raise RuntimeError(self.problem or "StyleTTS2 is not ready")
        raise RuntimeError("StyleTTS2 is loaded, but its synthesis needs the reference voice "
                           "prepared first; use another voice until that step is added")


class ParlerTTSBackend(Backend):
    """Parler-TTS: a written description decides how the voice sounds."""

    name = "parler"

    def __init__(self, rate: int = 0, volume: int = 100, model: str = "",
                 description: str = "") -> None:
        self.rate = int(rate)
        self.volume = int(volume)
        self.model = (model or "parler-tts/parler-tts-mini-v1").strip()
        self.description = (description or
                            "A clear, calm voice speaking at a normal pace.").strip()
        self._model = None
        self._tokenizer = None
        self.available = False
        self.problem = ""
        try:
            from parler_tts import ParlerTTSForConditionalGeneration  # type: ignore
            from transformers import AutoTokenizer  # type: ignore

            self._model = ParlerTTSForConditionalGeneration.from_pretrained(self.model)
            self._tokenizer = AutoTokenizer.from_pretrained(self.model)
            self.available = True
        except Exception as exc:
            self.problem = ("the parler-tts package and its weights are not installed: "
                            + str(exc) + ". It needs PyTorch and about 3 GB of weights")

    def speak(self, text: str) -> None:
        if self._model is None or self._tokenizer is None:
            raise RuntimeError(self.problem or "Parler-TTS is not ready")
        import scipy.io.wavfile  # type: ignore

        description = self._tokenizer(self.description, return_tensors="pt")
        words = self._tokenizer(text, return_tensors="pt")
        sound = self._model.generate(
            input_ids=description.input_ids,
            attention_mask=description.attention_mask,
            prompt_input_ids=words.input_ids,
            prompt_attention_mask=words.attention_mask,
        )
        audio = sound.cpu().numpy().squeeze()
        handle, path = tempfile.mkstemp(suffix=".wav", prefix="assistant-parler-")
        os.close(handle)
        try:
            scipy.io.wavfile.write(path, self._model.config.sampling_rate, audio)
            play_wav(path, self.volume)
        finally:
            try:
                os.unlink(path)
            except OSError:
                pass


def play_wav(path: str, volume: int = 100) -> None:
    """Play a WAV file on this machine and wait for it to finish."""
    if winutil.is_windows():
        import winsound

        winsound.PlaySound(path, winsound.SND_FILENAME)
        return
    for player in ("afplay", "aplay", "paplay"):
        exe = shutil.which(player)
        if exe:
            proc.run([exe, path], capture_output=True, timeout=600)
            return
    raise RuntimeError("no program was found to play the sound")


def play_samples(samples, sample_rate: int, volume: int = 100) -> None:
    """Play a list of samples through a temporary WAV file, and wait for it."""
    import array

    scale = max(0, min(100, int(volume))) / 100.0
    frames = array.array("h")
    for value in samples:
        clipped = max(-1.0, min(1.0, float(value) * scale))
        frames.append(int(clipped * 32767))
    handle, path = tempfile.mkstemp(suffix=".wav", prefix="assistant-kokoro-")
    os.close(handle)
    try:
        with wave.open(path, "wb") as stream:
            stream.setnchannels(1)
            stream.setsampwidth(2)
            stream.setframerate(int(sample_rate))
            stream.writeframes(frames.tobytes())
        play_wav(path, 100)
    finally:
        try:
            os.unlink(path)
        except OSError:
            pass


BACKENDS = (
    "windows-sapi",
    "windows-powershell",
    "pyttsx3",
    "kokoro",
    "espeak-ng",
    "espeak",
    "spd-say",
    "say",
    "coqui",
    "piper",
    "pico2wave",
    "flite",
    "festival",
    "mimic3",
    "f5tts",
    "qwen-tts",
    "cosyvoice",
    "bark",
    "melotts",
    "styletts2",
    "parler",
)


def _build_backend(name: str, rate: int, volume: int, voice: str,
                   kokoro_model: str, kokoro_voices: str,
                   piper_binary: str = "", piper_model: str = "",
                   coqui_model: str = "", f5tts_model: str = "",
                   qwen_tts_key: str = "", qwen_tts_model: str = "",
                   cosyvoice_model: str = "", melotts_language: str = "EN",
                   styletts2_model: str = "", styletts2_sample: str = "",
                   parler_model: str = "", parler_description: str = "") -> Optional[Backend]:
    if name == "piper":
        return piper_backend(piper_binary, piper_model, rate, volume)
    if name == "coqui":
        return CoquiBackend(rate, volume, coqui_model)
    if name == "f5tts":
        return F5TTSBackend(rate, volume, f5tts_model)
    if name == "qwen-tts":
        return QwenTTSBackend(rate, volume, qwen_tts_key, qwen_tts_model, voice)
    if name == "cosyvoice":
        return CosyVoiceBackend(rate, volume, cosyvoice_model)
    if name == "bark":
        return BarkBackend(rate, volume, voice)
    if name == "melotts":
        return MeloTTSBackend(rate, volume, melotts_language)
    if name == "styletts2":
        return StyleTTS2Backend(rate, volume, styletts2_model, styletts2_sample)
    if name == "parler":
        return ParlerTTSBackend(rate, volume, parler_model, parler_description)
    if name == "pico2wave":
        return PicoBackend(rate, volume, voice)
    if name == "flite":
        return CommandBackend(name, "flite", ["-t"], rate=rate, volume=volume, voice=voice)
    if name == "festival":
        return CommandBackend(name, "festival", ["--tts"], use_stdin=True,
                              rate=rate, volume=volume, voice=voice)
    if name == "mimic3":
        args = ["--voice", voice] if voice else []
        return CommandBackend(name, "mimic3", args, rate=rate, volume=volume, voice=voice)
    if name == "espeak-ng":
        return espeak_backend(name, "espeak-ng", rate, volume, voice)
    if name == "espeak":
        return espeak_backend(name, "espeak", rate, volume, voice)
    if name == "spd-say":
        args = ["-r", str(max(-100, min(100, int(rate) * 10))),
                "-i", str(max(-100, min(100, int(volume) - 100)))]
        if voice:
            args += ["-l", voice]
        return CommandBackend(name, "spd-say", args, rate=rate, volume=volume, voice=voice)
    if name == "say":
        args = ["-r", str(max(90, 175 + int(rate) * 15))]
        if voice:
            args += ["-v", voice]
        return CommandBackend(name, "say", args, rate=rate, volume=volume, voice=voice)
    if name == "kokoro":
        return KokoroBackend(rate, volume, voice, kokoro_model, kokoro_voices)
    if name == "windows-sapi":
        return Pywin32Backend(rate, volume, voice)
    if name == "pyttsx3":
        return Pyttsx3Backend(rate, volume, voice)
    if name == "windows-powershell":
        return PowerShellBackend(rate, volume, voice)
    return None


def detect_backend(rate: int = 0, volume: int = 100, voice: str = "",
                   preferred: str = "", kokoro_model: str = "",
                   kokoro_voices: str = "", piper_binary: str = "",
                   piper_model: str = "", coqui_model: str = "",
                   f5tts_model: str = "") -> Backend:
    """Pick the voice to use, trying the chosen one first."""
    order = list(BACKENDS)
    if preferred in order:
        order.remove(preferred)
        order.insert(0, preferred)
    for name in order:
        backend = _build_backend(name, rate, volume, voice, kokoro_model,
                                 kokoro_voices, piper_binary, piper_model, coqui_model,
                                 f5tts_model)
        if backend is not None and backend.available:
            return backend
    return NullBackend()


#: Words that appear in a Windows voice's name for each language. A chosen voice
#: that speaks the wrong language is why a reply can sound wrong even when the
#: voice is working: an English voice reading Hindi words is not a Hindi reply.
VOICE_LANGUAGE_WORDS = {
    "hindi": ("hindi", "hemant", "kalpana", "hi-in"),
    "english": ("english", "david", "zira", "mark", "hazel", "george", "en-in", "en-us",
                "en-gb"),
    "bengali": ("bengali", "bangla", "bn-in"),
    "tamil": ("tamil", "ta-in"),
    "telugu": ("telugu", "te-in"),
    "marathi": ("marathi", "mr-in"),
    "gujarati": ("gujarati", "gu-in"),
    "kannada": ("kannada", "kn-in"),
    "malayalam": ("malayalam", "ml-in"),
    "urdu": ("urdu", "ur-in"),
    "spanish": ("spanish", "es-es", "es-mx"),
    "french": ("french", "fr-fr"),
    "german": ("german", "de-de"),
    "arabic": ("arabic", "ar-sa"),
    "chinese": ("chinese", "zh-cn"),
    "japanese": ("japanese", "ja-jp"),
    "russian": ("russian", "ru-ru"),
    "portuguese": ("portuguese", "pt-br"),
}


#: Words that mark a voice as female or male, so a gender setting can pick one.
GENDER_WORDS = {
    "female": ("female", "woman", "samantha", "zira", "aria", "jenny", "kalpana",
               "swara", "heera", "veena"),
    "male": ("male", "man", "david", "mark", "ravi", "hemant", "guy", "ravi", "prabhat"),
}

#: The genders a person can choose. Empty means "no preference".
GENDERS = ("", "female", "male", "neutral")


def chime() -> None:
    """One short sound that says the words were caught. Never a voice.

    It is a sound rather than a sentence because it happens right after the
    microphone closes: a sentence there would be the app talking again the
    moment he stops, which is the thing he asked it never to do.
    """
    try:
        import sys

        if sys.platform.startswith("win"):
            import winsound

            winsound.Beep(880, 120)
            return
    except Exception:
        pass
    try:
        import sys

        sys.stdout.write("\a")
        sys.stdout.flush()
    except Exception:
        pass


def voice_for_gender(voices: Optional[List[str]], gender: str) -> str:
    """A voice from that list that matches the gender, or "" when none does.

    The list is whatever the engine offers; the answer is a name from it, so a
    voice is never invented. Neutral, empty or an unknown word all mean "no
    preference", which is the same as leaving the choice alone.
    """
    chosen = (gender or "").strip().lower()
    if chosen not in GENDER_WORDS:
        return ""
    names = [str(name) for name in (voices or [])]
    for name in names:
        lowered = name.lower()
        if any(word in lowered for word in GENDER_WORDS[chosen]):
            return name
    return ""


def voice_for_language(language: str, voices: Optional[List[str]] = None) -> str:
    """The installed voice that speaks this language, or empty when none does."""
    words = VOICE_LANGUAGE_WORDS.get((language or "").strip().lower(), ())
    if not words:
        return ""
    for name in (voices if voices is not None else list_voices()):
        lowered = name.lower()
        if any(word in lowered for word in words):
            return name
    return ""


def voice_gap(language: str) -> str:
    """A sentence when no installed voice speaks this language, or empty.

    A language with no voice of its own is said out loud as missing, rather than
    quietly read by a voice that speaks something else.
    """
    wanted = (language or "").strip().lower()
    if not wanted or wanted == "auto":
        return ""
    if not wanted in VOICE_LANGUAGE_WORDS:
        return ""
    if voice_for_language(wanted):
        return ""
    installed = list_voices()
    if not installed:
        return ("No voice that speaks " + wanted + " is installed on this computer, so the "
                "answers will be spoken by the Windows default voice. Add the language in "
                "Windows Settings, Time and language, Speech.")
    return ("No voice that speaks " + wanted + " is installed, so the answers will be spoken "
            "by the Windows default voice. Installed voices: " + ", ".join(installed[:6])
            + ". Add the language in Windows Settings, Time and language, Speech.")


_VOICE_CACHE: Optional[List[str]] = None


def list_voices() -> List[str]:
    """The voices this machine offers by name. Empty when it cannot say.

    The answer is cached: asking Windows for its voices starts PowerShell, so it
    happens once, and never while the window is being built.
    """
    global _VOICE_CACHE
    if _VOICE_CACHE is not None:
        return list(_VOICE_CACHE)
    if not winutil.is_windows():
        _VOICE_CACHE = []
        return []
    script = (
        "Add-Type -AssemblyName System.Speech;"
        "$voice = New-Object System.Speech.Synthesis.SpeechSynthesizer;"
        "$voice.GetInstalledVoices() | ForEach-Object { $_.VoiceInfo.Name };"
    )
    code, out, _err = winutil.run_powershell(script, timeout=20)
    if code != 0:
        return []
    _VOICE_CACHE = [line.strip() for line in out.splitlines() if line.strip()]
    return list(_VOICE_CACHE)


def describe_backends(rate: int = 0, volume: int = 100, voice: str = "",
                      kokoro_model: str = "", kokoro_voices: str = "",
                      piper_binary: str = "", piper_model: str = "",
                      coqui_model: str = "", f5tts_model: str = "") -> List[Tuple[str, bool, str]]:
    """(name, available, reason) for every voice engine, for the settings screen."""
    rows: List[Tuple[str, bool, str]] = []
    for name in BACKENDS:
        backend = _build_backend(name, rate, volume, voice, kokoro_model,
                                 kokoro_voices, piper_binary, piper_model, coqui_model,
                                 f5tts_model)
        if backend is None:
            rows.append((name, False, "unknown engine"))
            continue
        reason = getattr(backend, "problem", "")
        if not backend.available and not reason:
            reason = "not available on this machine"
        rows.append((name, bool(backend.available), reason))
    return rows


class Pywin32Backend(Backend):
    """SAPI through pywin32: the fastest option on Windows."""

    name = "windows-sapi"

    def __init__(self, rate: int = 0, volume: int = 100, voice: str = "") -> None:
        self._voice = None
        try:
            import win32com.client  # type: ignore

            voice_object = win32com.client.Dispatch("SAPI.SpVoice")
            voice_object.Rate = int(rate)
            voice_object.Volume = int(volume)
            if voice:
                for token in voice_object.GetVoices():
                    if str(token.GetDescription()) == voice:
                        voice_object.Voice = token
                        break
            self._voice = voice_object
            self.available = True
        except Exception:
            self.available = False

    def speak(self, text: str) -> None:
        if self._voice is None:
            raise RuntimeError("SAPI is not ready")
        self._voice.Speak(text)

    def stop(self) -> None:
        try:
            if self._voice is not None:
                self._voice.Speak("", 2)  # 2 = purge queued speech
        except Exception:
            pass


class Speaker:
    """A queue in front of one voice."""

    def __init__(self, backend: Optional[Backend] = None, enabled: bool = True,
                 rate: int = 0, volume: int = 100, voice: str = "",
                 preferred: str = "", kokoro_model: str = "",
                 kokoro_voices: str = "", piper_binary: str = "",
                 piper_model: str = "", coqui_model: str = "",
                 f5tts_model: str = "") -> None:
        self.backend = backend if backend is not None else detect_backend(
            rate, volume, voice, preferred, kokoro_model, kokoro_voices,
            piper_binary, piper_model, coqui_model, f5tts_model,
        )
        self.enabled = bool(enabled) and self.backend.available
        self._queue: "queue.Queue[Optional[str]]" = queue.Queue()
        self._idle = threading.Event()
        self._idle.set()
        self._thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()
        self._failures = 0
        self.error: Optional[str] = None

    @property
    def voice_name(self) -> str:
        if self.enabled:
            return self.backend.name
        return "none"

    def apply(self, rate: Optional[int] = None, volume: Optional[int] = None,
              voice: Optional[str] = None) -> bool:
        """Ask the voice to change now, without restarting the assistant."""
        try:
            return bool(self.backend.apply(rate=rate, volume=volume, voice=voice))
        except Exception:
            return False

    def say(self, text: str) -> None:
        spoken = clean(text)
        if not self.enabled or not spoken:
            return
        self._start()
        self._idle.clear()
        self._queue.put(spoken)

    def _start(self) -> None:
        with self._lock:
            if self._thread is not None and self._thread.is_alive():
                return
            self._thread = threading.Thread(target=self._run, name="assistant-speech", daemon=True)
            self._thread.start()

    def _run(self) -> None:
        while True:
            item = self._queue.get()
            try:
                if item is None:
                    return
                self.backend.speak(item)
                self._failures = 0
            except Exception as exc:  # a broken voice must never stop the assistant
                self._failures += 1
                self.error = str(exc)
                if self._failures == 1:
                    # The chosen voice may be the trouble rather than the engine:
                    # try the plain default voice once before saying anything.
                    try:
                        self.backend.apply(voice="")
                        self.backend.speak(item)
                        self._failures = 0
                        self.error = None
                        continue
                    except Exception as second:
                        self.error = str(second)
                        self._failures = 2
                if self._failures >= 3:
                    self.enabled = False
                    self.error = ("the voice stopped working: " + str(self.error or "")
                                  + ". The answers are still written on the screen.")
            finally:
                self._queue.task_done()
                if self._queue.unfinished_tasks == 0:
                    self._idle.set()

    def stop(self) -> None:
        """Stop speaking now, and drop anything still queued."""
        while True:
            try:
                self._queue.get_nowait()
            except queue.Empty:
                break
            else:
                self._queue.task_done()
        try:
            self.backend.stop()
        except Exception:
            pass
        self._idle.set()

    def wait(self, timeout: float = 30.0) -> None:
        """Wait until everything queued has been spoken (used before exit)."""
        self._idle.wait(timeout)

    def _busy(self) -> bool:
        thread = self._thread
        return thread is not None and thread.is_alive()

    def close(self) -> None:
        if self._thread is not None and self._thread.is_alive():
            self._queue.put(None)
            self.wait(5.0)
        try:
            self.backend.stop()
        except Exception:
            pass
