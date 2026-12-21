"""Hearing: the microphone turned into words, by the best engine on the machine.

Three engines, tried in the order asked for:

1. **faster-whisper**, running on this computer, small model by default. This is
   the first choice because it is accurate, it works offline, and it is the one
   that copes with an accent and with Hindi.
2. **a speech-to-text API**, when an address and a key are set in the settings.
3. **Windows' own System.Speech**, kept only as a last resort, because it is the
   engine that kept mishearing.

Two rules run through all of it:

* nothing is ever acted on from a phrase the engine was unsure about: a
  low-confidence answer is read back as a question, not obeyed;
* every attempt reports which engine listened, how loud the microphone was and
  how sure the words are, so the person can see and hear why something was or
  was not done.
"""
from __future__ import annotations

import io
import json
import math
import os
import urllib.error
import urllib.request
import wave
from dataclasses import dataclass, field
from typing import Dict, Optional, Tuple

from . import listening

#: The engine names, as they are said out loud.
ENGINE_LOCAL = "faster-whisper, on this computer"
ENGINE_API = "the speech-to-text API"
ENGINE_WINDOWS = "Windows speech recognition, the last resort"

#: Which engine to use: automatic, or one of these named ones.
ENGINES = ("auto", "faster-whisper", "api", "windows")

#: Every language the speech engine knows - the ninety-nine faster-whisper
#: names them - and the code it wants for each. "auto" hands the choice to the
#: engine, which is what a person who switches between Hindi and English
#: mid-sentence needs. A code typed in the settings that is not here is passed
#: straight through, so a language this table has missed still works.
LANGUAGES: Dict[str, Optional[str]] = {
    "auto": None,
    "afrikaans": "af",
    "amharic": "am",
    "arabic": "ar",
    "assamese": "as",
    "azerbaijani": "az",
    "bashkir": "ba",
    "belarusian": "be",
    "bulgarian": "bg",
    "bengali": "bn",
    "tibetan": "bo",
    "breton": "br",
    "bosnian": "bs",
    "catalan": "ca",
    "czech": "cs",
    "welsh": "cy",
    "danish": "da",
    "german": "de",
    "greek": "el",
    "english": "en",
    "esperanto": "eo",
    "spanish": "es",
    "estonian": "et",
    "basque": "eu",
    "persian": "fa",
    "finnish": "fi",
    "faroese": "fo",
    "french": "fr",
    "galician": "gl",
    "gujarati": "gu",
    "hausa": "ha",
    "hebrew": "he",
    "hindi": "hi",
    "croatian": "hr",
    "hungarian": "hu",
    "armenian": "hy",
    "indonesian": "id",
    "icelandic": "is",
    "italian": "it",
    "japanese": "ja",
    "javanese": "jv",
    "georgian": "ka",
    "kazakh": "kk",
    "khmer": "km",
    "kannada": "kn",
    "korean": "ko",
    "latin": "la",
    "luxembourgish": "lb",
    "lingala": "ln",
    "lao": "lo",
    "lithuanian": "lt",
    "latvian": "lv",
    "malagasy": "mg",
    "maori": "mi",
    "macedonian": "mk",
    "malayalam": "ml",
    "mongolian": "mn",
    "marathi": "mr",
    "malay": "ms",
    "maltese": "mt",
    "burmese": "my",
    "nepali": "ne",
    "dutch": "nl",
    "norwegian nynorsk": "nn",
    "norwegian": "no",
    "occitan": "oc",
    "punjabi": "pa",
    "polish": "pl",
    "pashto": "ps",
    "portuguese": "pt",
    "romanian": "ro",
    "russian": "ru",
    "sanskrit": "sa",
    "sindhi": "sd",
    "sinhala": "si",
    "slovak": "sk",
    "slovenian": "sl",
    "shona": "sn",
    "somali": "so",
    "albanian": "sq",
    "serbian": "sr",
    "sundanese": "su",
    "swedish": "sv",
    "swahili": "sw",
    "tamil": "ta",
    "telugu": "te",
    "tajik": "tg",
    "thai": "th",
    "turkmen": "tk",
    "tagalog": "tl",
    "turkish": "tr",
    "tatar": "tt",
    "ukrainian": "uk",
    "urdu": "ur",
    "uzbek": "uz",
    "vietnamese": "vi",
    "yiddish": "yi",
    "yoruba": "yo",
    "cantonese": "yue",
    "chinese": "zh",
}

#: Six seconds is a spoken command with room to breathe.
DEFAULT_SECONDS = 6.0

#: Below this, the words are read back and the person is asked to say it again.
LOW_CONFIDENCE = 0.55

#: 16 kHz mono is what every speech model here expects.
SAMPLE_RATE = 16000

#: Models already loaded, by name, so the second phrase does not pay for the
#: first one again.
_LOADED: Dict[Tuple[str, str, str], object] = {}


@dataclass
class Hearing:
    """One attempt at hearing a phrase, with everything that was measured."""

    text: str = ""
    engine: str = ""
    confidence: float = 0.0
    level: int = 0
    error: str = ""
    notes: list = field(default_factory=list)

    @property
    def ok(self) -> bool:
        """Whether words came back."""
        return bool((self.text or "").strip())

    @property
    def unsure(self) -> bool:
        """Whether the engine was not sure enough to act on it."""
        return self.ok and self.confidence < LOW_CONFIDENCE

    def describe(self) -> str:
        """What to say about this attempt, in one sentence."""
        if self.error:
            return self.error
        if not self.ok:
            return "I did not hear any words in that."
        line = "I heard, through " + self.engine + ": " + self.text.strip()
        if self.confidence:
            line += " (sureness " + str(int(round(self.confidence * 100))) + " out of 100)"
        else:
            line += " (that engine does not report how sure it is)"
        return line


# --------------------------------------------------------------------- settings

def language_of(config) -> Optional[str]:
    """The language code to hand the engine, or None to let it decide.

    A name in the list becomes its code, a code typed by hand is passed through
    as it is, and anything unreadable means "let the engine work it out".
    """
    choice = ""
    if config is not None:
        try:
            choice = str(config.get("stt_language") or "auto").strip().lower()
        except Exception:
            choice = "auto"
    if choice in LANGUAGES:
        return LANGUAGES[choice]
    if choice and len(choice) <= 5 and choice.replace("-", "").replace("_", "").isalpha():
        return choice
    return None


def model_size_of(config) -> str:
    """Which faster-whisper model to load: small unless the person chose another."""
    size = ""
    if config is not None:
        try:
            size = str(config.get("stt_model") or "small").strip().lower()
        except Exception:
            size = "small"
    return size or "small"


def seconds_of(config) -> float:
    """How long one phrase is listened for."""
    try:
        value = float(config.get("stt_seconds") or DEFAULT_SECONDS)
    except Exception:
        value = DEFAULT_SECONDS
    return min(30.0, max(1.0, value))


def wanted_engine(config) -> str:
    """Which engine the settings ask for: auto, or one named engine."""
    choice = ""
    if config is not None:
        try:
            choice = str(config.get("stt_engine") or "auto").strip().lower()
        except Exception:
            choice = "auto"
    return choice if choice in ENGINES else "auto"


# -------------------------------------------------------------------- recording

def record(seconds: float = DEFAULT_SECONDS, rate: int = SAMPLE_RATE) -> Tuple[bytes, int, str]:
    """One phrase from the microphone: WAV bytes, the level seen, and any error.

    The level is the loudest sample as a number out of 100, so a person can see
    that the microphone is working before blaming the recogniser.
    """
    try:
        import numpy  # noqa: F401  (faster-whisper brings it in)
        import sounddevice
    except Exception:
        return b"", 0, ("the microphone cannot be read because sounddevice and numpy are not "
                        "installed (python -m pip install sounddevice numpy)")
    try:
        frames = sounddevice.rec(int(seconds * rate), samplerate=rate, channels=1,
                                 dtype="int16", blocking=True)
    except Exception as exc:
        return b"", 0, "the microphone could not be opened: " + str(exc)
    try:
        import numpy

        array = numpy.asarray(frames).reshape(-1)
        peak = int(abs(int(array.max(initial=0))) if array.size else 0)
        trough = int(abs(int(array.min(initial=0))) if array.size else 0)
        loudest = max(peak, trough)
        level = int(round(min(100.0, loudest * 100.0 / 32768.0)))
        data = array.astype("int16").tobytes()
    except Exception as exc:
        return b"", 0, "what the microphone returned could not be read: " + str(exc)
    return wav_bytes(data, rate), level, ""


def record_phrase(max_seconds: float = 8.0, rate: int = SAMPLE_RATE,
                  silence: float = 0.5, floor: int = 3) -> Tuple[bytes, int, str]:
    """One spoken phrase: it ends when he stops talking, not when a timer does.

    This is what keeps the assistant quick. Sound is read in tenths of a second;
    the phrase ends half a second after the voice stops, or at ``max_seconds``,
    whichever comes first. Sound quieter than ``floor`` out of 100 is treated as
    room noise: it is kept for the engine but it never counts as speech, so a
    hum or a door does not start a phrase.
    """
    try:
        import numpy
        import sounddevice
    except Exception:
        return b"", 0, ("the microphone cannot be read because sounddevice and numpy are not "
                        "installed (python -m pip install sounddevice numpy)")
    block = max(1, int(rate * 0.1))
    pieces = []
    loudest = 0
    speech_seen = 0.0
    quiet_run = 0.0
    spoken_for = 0.0
    try:
        with sounddevice.InputStream(samplerate=rate, channels=1, dtype="int16") as stream:
            while spoken_for < max_seconds:
                frames, _overflow = stream.read(block)
                array = numpy.asarray(frames).reshape(-1)
                if array.size == 0:
                    break
                pieces.append(array)
                peak = int(abs(array).max()) if array.size else 0
                loudest = max(loudest, peak)
                level = int(round(min(100.0, peak * 100.0 / 32768.0)))
                spoken_for += block / float(rate)
                if level >= floor:
                    speech_seen += block / float(rate)
                    quiet_run = 0.0
                elif speech_seen:
                    quiet_run += block / float(rate)
                    if quiet_run >= silence:
                        break
    except Exception as exc:
        return b"", 0, "the microphone could not be opened: " + str(exc)
    if not pieces:
        return b"", 0, ""
    joined = numpy.concatenate(pieces).astype("int16")
    return wav_bytes(joined.tobytes(), rate), int(round(min(100.0, loudest * 100.0 / 32768.0))), ""


def wav_bytes(pcm: bytes, rate: int = SAMPLE_RATE) -> bytes:
    """Wrap raw 16-bit mono samples in a WAV header, which every model expects."""
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(rate)
        handle.writeframes(pcm)
    return buffer.getvalue()


# ---------------------------------------------------------------------- engines

def local_ready() -> Tuple[bool, str]:
    """Whether faster-whisper can run here, and what is missing if it cannot."""
    try:
        import faster_whisper  # noqa: F401
    except Exception:
        return False, ("faster-whisper is not installed (python -m pip install faster-whisper); "
                       "the download dialog can install it")
    try:
        import sounddevice  # noqa: F401
    except Exception:
        return False, ("sounddevice is not installed, so the microphone cannot be read "
                       "(python -m pip install sounddevice)")
    return True, ""


def _load_model(size: str, device: str = "cpu", compute: str = "int8"):
    """One faster-whisper model, loaded once and kept."""
    key = (size, device, compute)
    if key in _LOADED:
        return _LOADED[key]
    from faster_whisper import WhisperModel

    model = WhisperModel(size, device=device, compute_type=compute)
    _LOADED[key] = model
    return model


def transcribe_local(wav: bytes, language: Optional[str] = None, size: str = "small",
                     device: str = "cpu", compute: str = "int8") -> Hearing:
    """Words from WAV bytes, through faster-whisper on this computer."""
    if not wav:
        return Hearing(engine=ENGINE_LOCAL, error="there was no sound to transcribe")
    try:
        model = _load_model(size, device, compute)
    except Exception as exc:
        return Hearing(engine=ENGINE_LOCAL,
                       error="faster-whisper could not load the " + size + " model: " + str(exc))
    try:
        segments, info = model.transcribe(io.BytesIO(wav), language=language, vad_filter=True)
        words = []
        sureness = []
        for segment in segments:
            text = str(getattr(segment, "text", "") or "").strip()
            if text:
                words.append(text)
            try:
                sureness.append(math.exp(float(getattr(segment, "avg_logprob", 0.0))))
            except Exception:
                continue
    except Exception as exc:
        return Hearing(engine=ENGINE_LOCAL, error="faster-whisper could not read that: " + str(exc))
    text = " ".join(words).strip()
    confidence = sum(sureness) / len(sureness) if sureness else 0.0
    heard = Hearing(text=text, engine=ENGINE_LOCAL, confidence=round(confidence, 3))
    spoken = str(getattr(info, "language", "") or "")
    if spoken:
        heard.notes.append("the engine heard the language as " + spoken)
    return heard


def api_ready(config) -> Tuple[bool, str]:
    """Whether an API speech-to-text route is set up."""
    if config is None:
        return False, "no settings to read an API address from"
    address = str(config.get("stt_api_url") or "").strip()
    key = str(config.get("stt_api_key") or "").strip() or str(config.get("ai_key") or "").strip()
    if not address:
        return False, "no speech-to-text address is set (settings set stt_api_url ADDRESS)"
    if not key:
        return False, "no key is set for the speech-to-text API (settings set stt_api_key KEY)"
    return True, ""


def transcribe_api(wav: bytes, config, language: Optional[str] = None) -> Hearing:
    """Words from WAV bytes, through an OpenAI-compatible transcription address."""
    ready, why = api_ready(config)
    if not ready:
        return Hearing(engine=ENGINE_API, error=why)
    if not wav:
        return Hearing(engine=ENGINE_API, error="there was no sound to transcribe")
    address = str(config.get("stt_api_url") or "").strip().rstrip("/")
    key = (str(config.get("stt_api_key") or "").strip()
           or str(config.get("ai_key") or "").strip())
    model = str(config.get("stt_api_model") or "whisper-1").strip() or "whisper-1"
    boundary = "----aio" + os.urandom(8).hex()
    parts = []
    for name, value in (("model", model), ("response_format", "json")):
        parts.append(("--" + boundary + "\r\nContent-Disposition: form-data; name=\"" + name
                      + "\"\r\n\r\n" + value + "\r\n").encode("utf-8"))
    if language:
        parts.append(("--" + boundary + "\r\nContent-Disposition: form-data; name=\"language\""
                      "\r\n\r\n" + language + "\r\n").encode("utf-8"))
    parts.append(("--" + boundary + "\r\nContent-Disposition: form-data; name=\"file\"; "
                  "filename=\"phrase.wav\"\r\nContent-Type: audio/wav\r\n\r\n").encode("utf-8"))
    parts.append(wav)
    parts.append(("\r\n--" + boundary + "--\r\n").encode("utf-8"))
    body = b"".join(parts)
    request = urllib.request.Request(
        address + "/audio/transcriptions",
        data=body,
        headers={"Content-Type": "multipart/form-data; boundary=" + boundary,
                 "Accept": "application/json",
                 "Authorization": "Bearer " + key},
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            data = json.loads(response.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as exc:
        if exc.code in (401, 403):
            return Hearing(engine=ENGINE_API, error="the speech-to-text API refused the key")
        return Hearing(engine=ENGINE_API,
                       error="the speech-to-text API answered with code " + str(exc.code))
    except (urllib.error.URLError, OSError):
        return Hearing(engine=ENGINE_API, error="the speech-to-text API could not be reached")
    except ValueError:
        return Hearing(engine=ENGINE_API, error="the speech-to-text API's answer could not be read")
    text = str((data or {}).get("text") or "").strip()
    heard = Hearing(text=text, engine=ENGINE_API)
    try:
        heard.confidence = float((data or {}).get("confidence"))
    except (TypeError, ValueError):
        heard.confidence = 0.0
        heard.notes.append("the API did not say how sure it is")
    return heard


def transcribe_windows(timeout: float = 8.0) -> Hearing:
    """Words from Windows' own recogniser, which is the last resort."""
    if not listening.available():
        return Hearing(engine=ENGINE_WINDOWS, error=listening.NO_RECOGNITION)
    text = listening.listen_once(timeout=timeout)
    # Windows' engine does not report a confidence through this route, so it is
    # not given one: a made-up number would be worse than none.
    return Hearing(text=(text or "").strip(), engine=ENGINE_WINDOWS, confidence=0.0)


def hear(config, seconds: Optional[float] = None) -> Hearing:
    """One phrase, from the best engine this machine can offer."""
    choice = wanted_engine(config)
    length = seconds if seconds is not None else seconds_of(config)
    language = language_of(config)
    size = model_size_of(config)

    if choice in ("auto", "faster-whisper"):
        ready, why = local_ready()
        if ready:
            wav, level, error = record_phrase(max(1.0, min(30.0, length + 2.0)))
            if error:
                heard = Hearing(engine=ENGINE_LOCAL, error=error, level=level)
            else:
                heard = transcribe_local(wav, language=language, size=size)
                heard.level = level
            if heard.ok or choice == "faster-whisper":
                return heard
            first_error = heard.error
        else:
            first_error = why
    else:
        first_error = ""

    if choice in ("auto", "api"):
        ready, why = api_ready(config)
        if ready:
            wav, level, error = record_phrase(max(1.0, min(30.0, length + 2.0)))
            if error:
                heard = Hearing(engine=ENGINE_API, error=error, level=level)
            else:
                heard = transcribe_api(wav, config, language=language)
                heard.level = level
            if heard.ok or choice == "api":
                return heard
            if not first_error:
                first_error = heard.error
        elif not first_error:
            first_error = why

    if choice in ("auto", "windows"):
        heard = transcribe_windows()
        if heard.ok or choice == "windows":
            return heard
        if not first_error:
            first_error = heard.error

    return Hearing(error=first_error or "no speech engine is available on this machine")


def describe(config) -> str:
    """One line about how hearing will work here, for `doctor` and the window."""
    ready, why = local_ready()
    if ready:
        return ("Hearing uses faster-whisper on this computer, the "
                + model_size_of(config) + " model, language "
                + str(config.get("stt_language") or "auto") + ".")
    api, api_why = api_ready(config)
    if api:
        return "Hearing uses the speech-to-text API at " + str(config.get("stt_api_url")) + "."
    if listening.available():
        return ("Hearing falls back to Windows speech recognition, the last resort. "
                "faster-whisper would hear better: " + why)
    return "Hearing is not available yet: " + why + "; and " + api_why + "."
