"""Spoken output.

The voice runs on its own thread so the prompt never freezes while the
assistant is talking. If no voice can be found the assistant keeps working
with text only, and says so once in the log.
"""
from __future__ import annotations

import json
import os
import queue
import re
import shutil
import subprocess
import tempfile
import threading
import urllib.error
import urllib.request
import wave
from typing import Any, Dict, List, Optional, Tuple

from . import proc
from . import winutil


class SpeechInterrupted(Exception):
    """This utterance was stopped on purpose, so it is not a failure of the voice.

    The queue treats a voice that raises as broken, and after three failures it
    switches itself off. A sentence cut short because the person pressed the
    talk key must not count towards that, or stopping it a few times would
    silence the assistant for good.
    """


#: Whatever is making a sound right now, and how to stop it. A WAV being played
#: is not a voice with a stop() of its own, so it registers one here.
_SOUND: Dict[str, Any] = {"stop": None}
_SOUND_LOCK = threading.Lock()


def _register_sound(stop) -> None:
    with _SOUND_LOCK:
        _SOUND["stop"] = stop


def _clear_sound() -> None:
    with _SOUND_LOCK:
        _SOUND["stop"] = None


def stop_sound() -> bool:
    """Stop whatever is playing now. True when there was something to stop."""
    with _SOUND_LOCK:
        stop = _SOUND["stop"]
        _SOUND["stop"] = None
    if stop is None:
        return False
    try:
        stop()
    except Exception:
        return False
    return True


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
    """The Windows System.Speech voice, used through PowerShell.

    The sentence is spoken by a child process, so stopping it is stopping that
    process. Without this, stop() only emptied the queue and the sentence being
    spoken carried on to the end - which is what talking over him during
    dictation actually was.
    """

    name = "windows-powershell"

    def __init__(self, rate: int = 0, volume: int = 100, voice: str = "") -> None:
        self.rate = rate
        self.volume = volume
        self.voice = voice
        self.available = winutil.is_windows()
        self._child = None
        self._stopped = False

    def speak(self, text: str) -> None:
        script, path = winutil.powershell_speech_script(text, self.rate, self.volume, self.voice)
        self._stopped = False
        try:
            try:
                argv = proc.powershell_argv(script)
            except OSError as exc:
                raise RuntimeError("the Windows voice could not be started: " + str(exc))
            try:
                child = proc.popen(argv, stdout=subprocess.DEVNULL,
                                   stderr=subprocess.DEVNULL)
            except OSError as exc:
                raise RuntimeError("the Windows voice could not be started: " + str(exc))
            self._child = child
            try:
                code = child.wait(timeout=180)
            except subprocess.TimeoutExpired:
                child.kill()
                raise RuntimeError("the Windows voice did not finish in time")
            finally:
                self._child = None
            if self._stopped:
                self._stopped = False
                raise SpeechInterrupted()
            if code != 0:
                raise RuntimeError("the Windows voice did not finish")
        finally:
            try:
                os.unlink(path)
            except OSError:
                pass

    def stop(self) -> None:
        child, self._child = self._child, None
        if child is None or child.poll() is not None:
            return
        self._stopped = True
        try:
            child.terminate()
        except Exception:
            try:
                child.kill()
            except Exception:
                pass
        # Wait for it to be gone rather than leaving it to die on its own: a
        # process still listed a moment after it was stopped looks like one the
        # app left running, and on Windows it keeps a handle on the file it was
        # reading until it exits.
        try:
            child.wait(timeout=2.0)
        except Exception:
            try:
                child.kill()
                child.wait(timeout=1.0)
            except Exception:
                pass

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
        self._child = None
        self._stopped = False

    def command(self, text: str = "") -> List[str]:
        parts = [self.path] + list(self.args)
        if not self.use_stdin:
            parts.append(text)
        return parts

    def speak(self, text: str) -> None:
        if not self.available:
            raise RuntimeError(self.problem)
        command = self.command(text)
        self._stopped = False
        try:
            child = proc.popen(
                command,
                stdin=subprocess.PIPE if self.use_stdin else subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
        except OSError as exc:
            raise RuntimeError(self.program + " could not be started: " + str(exc))
        self._child = child
        _out, err = "", ""
        try:
            try:
                _out, err = child.communicate(input=text if self.use_stdin else None,
                                              timeout=self.timeout)
            except subprocess.TimeoutExpired:
                child.kill()
                raise RuntimeError(self.program + " did not finish in time")
        finally:
            self._child = None
        if self._stopped:
            self._stopped = False
            raise SpeechInterrupted()
        if child.returncode != 0:
            reason = (err or _out or "").strip().splitlines()
            raise RuntimeError(self.program + " exited with " + str(child.returncode)
                               + (": " + reason[0] if reason else ""))

    def stop(self) -> None:
        child, self._child = self._child, None
        if child is None or child.poll() is not None:
            return
        self._stopped = True
        try:
            child.terminate()
        except Exception:
            try:
                child.kill()
            except Exception:
                pass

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


#: The voices a spoken conversation may use, on top of the ordinary answer
#: voice. Empty means the ordinary voice, so nothing changes until one is
#: chosen: this is not the voice that reads typed answers.
CONVERSATION_ENGINES = ("", "chatterbox", "chatterbox-api")

#: The 23 languages Chatterbox Multilingual speaks, by its own two-letter code,
#: exactly as chatterbox.mtl_tts.SUPPORTED_LANGUAGES lists them.
CHATTERBOX_LANGUAGES = {
    "ar": "Arabic", "da": "Danish", "de": "German", "el": "Greek", "en": "English",
    "es": "Spanish", "fi": "Finnish", "fr": "French", "he": "Hebrew", "hi": "Hindi",
    "it": "Italian", "ja": "Japanese", "ko": "Korean", "ms": "Malay", "nl": "Dutch",
    "no": "Norwegian", "pl": "Polish", "pt": "Portuguese", "ru": "Russian",
    "sv": "Swedish", "sw": "Swahili", "tr": "Turkish", "zh": "Chinese",
}

#: The hosted Chatterbox, for a machine that cannot run the weights itself.
#: fal runs it, charges per character, and takes at most 300 characters a call.
CHATTERBOX_API_URL = "https://fal.run/fal-ai/chatterbox/text-to-speech/multilingual"
CHATTERBOX_API_CHUNK = 300


def chatterbox_language_code(value: str) -> str:
    """The code Chatterbox wants, from "hi", "hi-IN", "Hindi" or "hindi".

    Empty when the language is not one of its 23, so a wrong setting is caught
    here instead of coming back as English read over Hindi words.
    """
    text = clean(value).lower().replace("_", "-")
    if not text:
        return ""
    if text in CHATTERBOX_LANGUAGES:
        return text
    base = text.split("-")[0]
    if base in CHATTERBOX_LANGUAGES:
        return base
    for code, name in CHATTERBOX_LANGUAGES.items():
        if name.lower() == text:
            return code
    return ""


def chatterbox_language_name(code: str) -> str:
    """The language name the hosted service wants, such as "hindi"."""
    return CHATTERBOX_LANGUAGES.get(chatterbox_language_code(code), "english").lower()


def chunks_for_api(text: str, limit: int = CHATTERBOX_API_CHUNK):
    """Split words into pieces the hosted service accepts.

    It takes at most 300 characters a call, so a long reply goes in pieces,
    each ending at a sentence where one is available, and a single word longer
    than the limit is cut rather than dropped.
    """
    words = clean(text)
    if not words:
        return []
    pieces = []
    current = ""
    for sentence in re.split(r"(?<=[.!?\u0964])\s+", words):
        if len(sentence) <= limit:
            candidate = (current + " " + sentence).strip()
            if len(candidate) <= limit:
                current = candidate
            else:
                if current:
                    pieces.append(current)
                current = sentence
            continue
        if current:
            pieces.append(current)
            current = ""
        for part in re.split(r"\s+", sentence):
            while len(part) > limit:
                pieces.append(part[:limit])
                part = part[limit:]
            candidate = (current + " " + part).strip()
            if len(candidate) <= limit:
                current = candidate
            else:
                if current:
                    pieces.append(current)
                current = part
    if current:
        pieces.append(current)
    return [piece for piece in pieces if piece.strip()]


def write_wav(path: str, samples, sample_rate: int) -> None:
    """Write samples between -1 and 1 as a 16-bit mono WAV file."""
    import array

    values = samples.tolist() if hasattr(samples, "tolist") else samples
    frames = array.array("h")
    for value in values:
        clipped = max(-1.0, min(1.0, float(value)))
        frames.append(int(clipped * 32767))
    with wave.open(path, "wb") as stream:
        stream.setnchannels(1)
        stream.setsampwidth(2)
        stream.setframerate(int(sample_rate))
        stream.writeframes(frames.tobytes())


class ChatterboxBackend(Backend):
    """Chatterbox Multilingual, on this computer's processor.

    The package is checked without importing it, because importing torch costs
    seconds and the settings screen builds every engine it lists. The weights,
    about 3.2 GB, are fetched and loaded the first time a sentence is spoken:
    the first reply after a start waits for that, later ones do not. A load
    that fails is remembered, so a retry does not start a second download.
    """

    name = "chatterbox"

    def __init__(self, rate: int = 0, volume: int = 100, model: str = "",
                 language: str = "en", t3: str = "v3") -> None:
        self.rate = int(rate)
        self.volume = int(volume)
        self.model = (model or "").strip()
        self.language = chatterbox_language_code(language) or "en"
        self.t3 = (t3 or "v3").strip().lower()
        self._engine = None
        self._failed = ""
        self.note = ""
        self.available = False
        self.problem = ""
        if not winutil.have_module("chatterbox"):
            self.problem = ("the chatterbox-tts package is not installed. It needs PyTorch, "
                            "runs on the processor with no GPU, and its weights are about 3.2 GB")
            return
        self.available = True

    def _load(self):
        if self._engine is not None:
            return self._engine
        if self._failed:
            raise RuntimeError(self._failed)
        # The weights alone are 3.2 GB and loading them needs more than that.
        # A machine below this is killed by the system while loading, with no
        # message at all, so it is refused here in words instead.
        try:
            from . import catalog

            total_gb = catalog.machine_memory_gb()
        except Exception:
            total_gb = 0.0
        if total_gb and total_gb < 3.5:
            self._failed = ("this machine has " + str(total_gb) + " GB of memory, and Chatterbox "
                            "needs about 4 GB free while it speaks. Use chatterbox-api for the "
                            "same voice over the internet, or choose another engine")
            raise RuntimeError(self._failed)
        try:
            import inspect

            from chatterbox.mtl_tts import ChatterboxMultilingualTTS  # type: ignore

            # The released package (0.1.7) has no t3_model argument and loads its
            # own v2 weights; newer builds take one and can load v3. Ask the
            # function what it accepts rather than assuming either.
            loader = (ChatterboxMultilingualTTS.from_local if self.model
                      else ChatterboxMultilingualTTS.from_pretrained)
            accepts_t3 = "t3_model" in inspect.signature(loader).parameters
            if self.model:
                engine = (ChatterboxMultilingualTTS.from_local(
                    self.model, "cpu", t3_model=self.t3) if accepts_t3
                    else ChatterboxMultilingualTTS.from_local(self.model, "cpu"))
            else:
                engine = (ChatterboxMultilingualTTS.from_pretrained(
                    device="cpu", t3_model=self.t3) if accepts_t3
                    else ChatterboxMultilingualTTS.from_pretrained(device="cpu"))
            if self.t3 and not accepts_t3:
                self.note = ("this version of chatterbox-tts loads its own multilingual weights, "
                             "so the t3 setting was ignored")
        except Exception as exc:
            self._failed = ("the Chatterbox weights could not be loaded: " + str(exc)
                            + ". It needs PyTorch and about 3.2 GB of weights on disk")
            raise RuntimeError(self._failed) from exc
        self._engine = engine
        return engine

    def speak(self, text: str) -> None:
        engine = self._load()
        sound = engine.generate(text, language_id=self.language)
        handle, path = tempfile.mkstemp(suffix=".wav", prefix="assistant-chatterbox-")
        os.close(handle)
        try:
            write_wav(path, sound.detach().cpu().numpy().squeeze(),
                      int(getattr(engine, "sr", 24000)))
            play_wav(path, self.volume)
        finally:
            try:
                os.unlink(path)
            except OSError:
                pass


class ChatterboxApiBackend(Backend):
    """The hosted Chatterbox, for a machine that cannot run the weights.

    Same model, reached over the network with a key, and paid for by the
    character. It answers with a file to fetch, so each piece is fetched and
    played in turn.
    """

    name = "chatterbox-api"

    def __init__(self, rate: int = 0, volume: int = 100, key: str = "",
                 language: str = "en", exaggeration: float = 0.5,
                 cfg: float = 0.5, opener=None) -> None:
        self.rate = int(rate)
        self.volume = int(volume)
        self.key = (key or "").strip()
        self.language = chatterbox_language_code(language) or "en"
        self.exaggeration = float(exaggeration)
        self.cfg = float(cfg)
        self._open = opener or urllib.request.urlopen
        self.available = False
        self.problem = ""
        if not self.key:
            self.problem = ("no Chatterbox API key is set (chatterbox_api_key). A key comes "
                            "from https://fal.ai/dashboard/keys, and it is charged by the "
                            "character: 0.025 dollars for 1000 characters")
            return
        self.available = True

    def _ask(self, piece: str) -> str:
        payload = {
            "text": piece,
            "voice": chatterbox_language_name(self.language),
            "exaggeration": self.exaggeration,
            "cfg_scale": self.cfg,
        }
        request = urllib.request.Request(
            CHATTERBOX_API_URL,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Authorization": "Key " + self.key,
                     "Content-Type": "application/json",
                     "Accept": "application/json"},
        )
        try:
            with self._open(request, timeout=90) as response:
                body = response.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as exc:
            if exc.code in (401, 403):
                raise RuntimeError("the Chatterbox service refused the key") from exc
            raise RuntimeError("the Chatterbox service answered with code "
                               + str(exc.code)) from exc
        except (urllib.error.URLError, OSError) as exc:
            raise RuntimeError("nothing answered at the Chatterbox service: "
                               + str(exc)) from exc
        try:
            data = json.loads(body)
        except ValueError:
            raise RuntimeError("the Chatterbox service answered with something unreadable")
        audio = data.get("audio") if isinstance(data, dict) else None
        url = audio.get("url") if isinstance(audio, dict) else ""
        if not url:
            raise RuntimeError("the Chatterbox service answered without a sound file")
        return str(url)

    def _fetch(self, url: str) -> str:
        handle, path = tempfile.mkstemp(suffix=".wav", prefix="assistant-chatterbox-api-")
        os.close(handle)
        try:
            with self._open(url, timeout=90) as response, open(path, "wb") as stream:
                stream.write(response.read())
        except Exception as exc:
            try:
                os.unlink(path)
            except OSError:
                pass
            raise RuntimeError("the sound file could not be fetched: " + str(exc)) from exc
        return path

    def speak(self, text: str) -> None:
        pieces = chunks_for_api(text)
        if not pieces:
            return
        for piece in pieces:
            path = self._fetch(self._ask(piece))
            try:
                play_wav(path, self.volume)
            finally:
                try:
                    os.unlink(path)
                except OSError:
                    pass


def play_wav(path: str, volume: int = 100) -> None:
    """Play a WAV file on this machine and wait for it to finish.

    Whatever is playing registers how to stop it, so a voice made of a WAV file
    can be cut off in the middle like any other. Without that, every voice that
    plays a file - Piper, Kokoro, Coqui and the rest - would talk over him for
    as long as the file ran.
    """
    if winutil.is_windows():
        import winsound

        _register_sound(lambda: winsound.PlaySound(None, 0))
        try:
            winsound.PlaySound(path, winsound.SND_FILENAME)
        finally:
            _clear_sound()
        return
    for player in ("afplay", "aplay", "paplay"):
        exe = shutil.which(player)
        if exe:
            child = proc.popen([exe, path], stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL)
            _register_sound(lambda child=child: child.poll() is None and child.terminate())
            try:
                child.wait(timeout=600)
            except subprocess.TimeoutExpired:
                child.kill()
            finally:
                _clear_sound()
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
    "chatterbox",
    "chatterbox-api",
)

#: Engines that are listed and can be chosen by name, but are never picked
#: automatically: they are large or paid, so they run only when someone chooses
#: one. Automatic choice keeps working exactly as it did before they existed.
OPT_IN_BACKENDS = frozenset({"chatterbox", "chatterbox-api"})


def _build_backend(name: str, rate: int, volume: int, voice: str,
                   kokoro_model: str, kokoro_voices: str,
                   piper_binary: str = "", piper_model: str = "",
                   coqui_model: str = "", f5tts_model: str = "",
                   qwen_tts_key: str = "", qwen_tts_model: str = "",
                   cosyvoice_model: str = "", melotts_language: str = "EN",
                   styletts2_model: str = "", styletts2_sample: str = "",
                   parler_model: str = "", parler_description: str = "",
                   chatterbox_model: str = "", chatterbox_language: str = "en",
                   chatterbox_t3: str = "v3", chatterbox_api_key: str = "") -> Optional[Backend]:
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
    if name == "chatterbox":
        return ChatterboxBackend(rate, volume, chatterbox_model, chatterbox_language,
                                 chatterbox_t3)
    if name == "chatterbox-api":
        return ChatterboxApiBackend(rate, volume, chatterbox_api_key, chatterbox_language)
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
                   f5tts_model: str = "", chatterbox_model: str = "",
                   chatterbox_language: str = "en", chatterbox_t3: str = "v3",
                   chatterbox_api_key: str = "") -> Backend:
    """Pick the voice to use, trying the chosen one first."""
    order = list(BACKENDS)
    if preferred in order:
        order.remove(preferred)
        order.insert(0, preferred)
    for name in order:
        if name in OPT_IN_BACKENDS and name != preferred:
            continue
        backend = _build_backend(name, rate, volume, voice, kokoro_model,
                                 kokoro_voices, piper_binary, piper_model, coqui_model,
                                 f5tts_model, chatterbox_model=chatterbox_model,
                                 chatterbox_language=chatterbox_language,
                                 chatterbox_t3=chatterbox_t3,
                                 chatterbox_api_key=chatterbox_api_key)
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
                      coqui_model: str = "", f5tts_model: str = "",
                      chatterbox_model: str = "", chatterbox_language: str = "en",
                      chatterbox_t3: str = "v3", chatterbox_api_key: str = "") -> List[Tuple[str, bool, str]]:
    """(name, available, reason) for every voice engine, for the settings screen."""
    rows: List[Tuple[str, bool, str]] = []
    for name in BACKENDS:
        backend = _build_backend(name, rate, volume, voice, kokoro_model,
                                 kokoro_voices, piper_binary, piper_model, coqui_model,
                                 f5tts_model, chatterbox_model=chatterbox_model,
                                 chatterbox_language=chatterbox_language,
                                 chatterbox_t3=chatterbox_t3,
                                 chatterbox_api_key=chatterbox_api_key)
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
                 f5tts_model: str = "", chatterbox_model: str = "",
                 chatterbox_language: str = "en", chatterbox_t3: str = "v3",
                 chatterbox_api_key: str = "") -> None:
        self.backend = backend if backend is not None else detect_backend(
            rate, volume, voice, preferred, kokoro_model, kokoro_voices,
            piper_binary, piper_model, coqui_model, f5tts_model,
            chatterbox_model, chatterbox_language, chatterbox_t3, chatterbox_api_key,
        )
        self.enabled = bool(enabled) and self.backend.available
        self._queue: "queue.Queue[Optional[str]]" = queue.Queue()
        self._idle = threading.Event()
        self._idle.set()
        self._thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()
        self._failures = 0
        self._closed = False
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
        # Closed means closed: a sentence asked for after the window has gone must
        # not start a voice process, because nothing would be left to stop it.
        if self._closed or not self.enabled or not spoken:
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
                if self._closed:
                    # The voice was shut down while this sentence was waiting.
                    return
                self.backend.speak(item)
                self._failures = 0
            except SpeechInterrupted:
                # Cut short on purpose: the person is about to speak, or asked it
                # to stop. Not a fault, and never counted as one.
                self._failures = 0
            except Exception as exc:  # a broken voice must never stop the assistant
                if self._closed:
                    # A sentence cut off by the shutdown itself is not a fault, and
                    # trying it again here would start a process nothing will stop.
                    return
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
        # A voice that plays a file has no stop() of its own, so the sound that
        # is playing is stopped here as well.
        stop_sound()
        self._idle.set()

    def wait(self, timeout: float = 30.0) -> None:
        """Wait until everything queued has been spoken (used before exit)."""
        self._idle.wait(timeout)

    def _busy(self) -> bool:
        thread = self._thread
        return thread is not None and thread.is_alive()

    def close(self) -> None:
        """Shut the voice down for good, and leave nothing of it running.

        Closing happens while a sentence may be half-spoken and while another one
        may be queued, so the door is shut first and only then is the queue
        emptied. Waiting on the queue alone was not enough: the sentence in
        progress could still finish, or be retried after its process was stopped,
        and either way a new voice process started after the window had already
        swept up the children it knew about. That process was left running with
        nothing to stop it. Nothing is spoken after this returns.
        """
        self._closed = True
        while True:
            try:
                self._queue.get_nowait()
            except queue.Empty:
                break
            else:
                self._queue.task_done()
        thread = self._thread
        if thread is not None and thread.is_alive():
            self._queue.put(None)
        try:
            self.backend.stop()
        except Exception:
            pass
        if thread is not None and thread.is_alive() and thread is not threading.current_thread():
            thread.join(5.0)
        if thread is not None and thread.is_alive():
            # Still inside a sentence that would not stop. Take the voice away so
            # that if it ever comes back it cannot start another one.
            self.backend = NullBackend()
        try:
            self.backend.stop()
        except Exception:
            pass
        stop_sound()
        self._idle.set()
