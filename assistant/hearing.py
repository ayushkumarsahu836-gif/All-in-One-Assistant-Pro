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
import time
import json
import math
import os
import platform
import sys
import urllib.error
import urllib.request
import wave
import zipfile
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from . import ear
from . import listening
from . import vocabulary

#: The engine names, as they are said out loud.
ENGINE_LOCAL = "faster-whisper, on this computer"

#: The streaming Hindi model, which hears the sentence while it is being said.
ENGINE_STREAM = "the streaming Hindi model, on this computer"

#: What a person hears when a phrase could not be turned into words. One plain
#: sentence telling him what to do next: the technical reason is kept in the
#: detail, which goes to the log and the report, never to his ears.
HEARING_FAILED = ("I could not make out the words. Try again, a little closer to the "
                  "microphone, or type it instead.")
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

#: How loud a phrase is lifted before it is transcribed. A quiet microphone is
#: the most common reason a clear sentence comes back as a guess: the model is
#: asked to read a whisper. The lift is a plain multiplication, it is capped so
#: it can never clip, and it is only ever applied when the sound is quiet.
TARGET_RMS = 0.06
MAX_GAIN = 8.0

#: Devices that are not a microphone in the room. A virtual cable is what he
#: used to test the interruption, and if Windows picks one as the default input
#: the app listens to itself or to nothing at all.
VIRTUAL_HINTS = ("cable", "virtual", "voicemeeter", "vb-audio", "stereo mix",
                 "loopback", "what u hear", "sound mapper", "monitor", "mix")


def _is_virtual(name: str) -> bool:
    """Whether a device name is one of the pretend microphones."""
    low = (name or "").lower()
    return any(hint in low for hint in VIRTUAL_HINTS)


def input_device(config=None):
    """The microphone to open: the one he named, or the first real one there is.

    A virtual cable, a stereo mix or a loopback is skipped when a real
    microphone is present, because those hear the computer rather than the
    room. Nothing is forced: when the only input on the machine is one of them,
    it is used, since a quiet recording is better than none.
    """
    try:
        import sounddevice
    except Exception:
        return None
    wanted = ""
    if config is not None:
        try:
            wanted = str(config.get("stt_device") or "").strip().lower()
        except Exception:
            wanted = ""
    try:
        devices = list(sounddevice.query_devices())
    except Exception:
        return None
    inputs = []
    for index, device in enumerate(devices):
        try:
            if int(device.get("max_input_channels") or 0) < 1:
                continue
        except Exception:
            continue
        inputs.append((index, str(device.get("name") or "")))
    if not inputs:
        return None
    if wanted:
        for index, name in inputs:
            if wanted == str(index) or wanted in name.lower():
                return index
    try:
        default_index = int(sounddevice.default.device[0])
    except Exception:
        default_index = -1
    for index, name in inputs:
        if index == default_index and not _is_virtual(name):
            return index
    for index, name in inputs:
        if not _is_virtual(name):
            return index
    return default_index if default_index >= 0 else inputs[0][0]


#: What the settings offer when nothing has been chosen: the microphone the app
#: picks for itself, which is the first real one it can find.
FIRST_REAL_MICROPHONE = "the first real microphone"


def device_choices() -> List[str]:
    """Every microphone here, as names a person can choose between.

    The pretend ones are kept in the list rather than hidden: a person who has
    deliberately set one up must be able to pick it, and a list that leaves out
    what is on the machine is a list that cannot be trusted.
    """
    found = [FIRST_REAL_MICROPHONE]
    try:
        import sounddevice

        for device in sounddevice.query_devices():
            try:
                if int(device.get("max_input_channels") or 0) < 1:
                    continue
            except Exception:
                continue
            name = str(device.get("name") or "").strip()
            if name and name not in found:
                found.append(name)
    except Exception:
        return found
    return found


def resample(frames, source_rate: int, target_rate: int):
    """The same sound at another rate, so a 48 kHz microphone still works.

    Plenty of USB microphones will not open at 16 kHz, which is what every
    speech model here wants. The device is opened at the rate it does support
    and the sound is read across at the rate the model needs, so the phrase is
    heard instead of failing with "invalid sample rate".
    """
    import numpy

    array = numpy.asarray(frames).reshape(-1)
    if source_rate == target_rate or array.size == 0:
        return array.astype("int16")
    count = max(1, int(round(array.size * float(target_rate) / float(source_rate))))
    positions = numpy.linspace(0.0, float(array.size - 1), count)
    read = numpy.interp(positions, numpy.arange(array.size), array.astype("float32"))
    return numpy.clip(numpy.round(read), -32768, 32767).astype("int16")


def normalise(samples, target: float = TARGET_RMS, most: float = MAX_GAIN):
    """The phrase, lifted to a level the model can read, and how far it was lifted.

    Only a quiet phrase is changed, the lift is capped, and the peak is kept
    below full scale so nothing clips: a loud phrase comes back untouched, and
    a silent one comes back untouched rather than amplified into noise.
    """
    try:
        import numpy
    except Exception:
        return samples, 0.0
    array = numpy.asarray(samples, dtype="float32")
    if array.size == 0:
        return array, 0.0
    loudness = float(numpy.sqrt(float(numpy.mean(array * array))))
    peak = float(numpy.max(numpy.abs(array))) if array.size else 0.0
    if loudness <= 1e-5 or peak <= 1e-5:
        return array, 0.0
    gain = target / loudness
    gain = min(gain, 0.9 / peak)
    gain = min(gain, most)
    if gain <= 1.05:
        return array, 0.0
    return array * gain, 20.0 * math.log10(gain)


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
    #: The technical reason a phrase failed, for the log and the report. It is
    #: never spoken: a person who cannot see the screen cannot read a traceback.
    detail: str = ""
    notes: list = field(default_factory=list)
    fallback: bool = False
    #: The language the engine heard, as its own code ("hi", "de", "ta"). Empty
    #: when it did not say. It is what decides whether the Hindi streaming model
    #: may be preferred over this reading.
    language: str = ""
    #: True when a word in the phrase could have been two known things, so the
    #: app will not decide it alone: the phrase is read back and asked about.
    uncertain: bool = False
    #: One short sentence naming what a mis-heard word was taken to be, said
    #: before the answer so he knows which command ran.
    announcement: str = ""

    @property
    def ok(self) -> bool:
        """Whether words came back."""
        return bool((self.text or "").strip())

    @property
    def unsure(self) -> bool:
        """Whether the words are not sure enough to act on without asking.

        Two things make a phrase doubtful: the engine's own sureness, and a word
        the correction layer could not decide between two known ones.
        """
        return self.ok and (self.confidence < LOW_CONFIDENCE or self.uncertain)

    def describe(self) -> str:
        """What to say about this attempt, in one sentence."""
        if self.error:
            return self.error
        if not self.ok:
            return "I did not hear any words in that."
        line = "I heard, through " + self.engine + ": " + self.text.strip()
        if self.fallback:
            line += (" (this is the weaker Windows engine, because the better one is not "
                     "installed)")
        if self.confidence:
            line += " (sureness " + str(int(round(self.confidence * 100))) + " out of 100)"
        else:
            line += " (that engine does not report how sure it is)"
        return line


# --------------------------------------------------------------------- settings

def language_of(config=None) -> Optional[str]:
    """The language to hand the engine: always None, so it works it out itself.

    He asked for this in his own words: listen in the language he is speaking,
    whatever comes in, with nothing for him to set. So there is no switch to get
    wrong and no stored answer to be stale - each phrase is handed over with no
    language at all, and the engine decides from the sound of that phrase. A
    Hindi sentence and an English one in the same minute are each read in their
    own language.

    The setting is kept in the file, and ignored: a copy that has "english"
    stored from before this change would otherwise keep forcing English on a
    Hindi sentence. ``LANGUAGES`` stays as the list of what the engine can hear.
    """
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
    """How long to wait for him to start speaking before giving up.

    It is no longer the length of a phrase: a phrase ends when he stops talking
    and a second of quiet has passed, so a whole paragraph can be dictated.
    """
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
        return b"", 0, ("the microphone cannot be read because the hearing engine is not "
                        "in this copy of the program yet. Press Install hearing.")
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


#: The longest one phrase may run. A dictation can be a whole paragraph, so the
#: cap is generous and the pause is what ends it, not a timer.
MAX_PHRASE = 30.0

#: How long a quiet spell ends a phrase. Long enough that a breath, a comma or a
#: thought in the middle of a sentence does not cut him off.
PAUSE = 1.0

#: How long a quiet spell ends a phrase in live listening, where the words are
#: being read as they arrive. Shorter, because the reading that has stopped
#: changing has already said the sentence is over: this is only the backstop for
#: a phrase the recogniser never made sense of.
PAUSE_SHORT = 0.5

#: How much of the room to listen to before deciding what counts as speech.
CALIBRATION = 0.3

#: How loud a block has to be, over the answer being spoken, before it counts as
#: him talking over it. Above the room and above the answer leaking back through
#: the microphone, so the app cannot cut itself off with its own voice.
INTERRUPT_LEVEL = 14

#: How many blocks in a row have to be his before the answer is cut. Two tenths
#: of a second: fast enough to feel like an interruption, slow enough that a
#: click or a trailing word cannot stop it by accident.
INTERRUPT_BLOCKS = 2


def _microphone_blocks(rate: int, block: int, device=None):
    """Read the microphone in small blocks, for as long as the caller asks.

    The rate asked for is 16 kHz, and a device that will not open at it is
    opened at 48 kHz and then at 44.1 kHz, with the sound read across to 16 kHz
    as it arrives. Nothing above cares which of those happened: every block that
    comes out of here is one tenth of a second at 16 kHz.
    """
    import sounddevice

    device = input_device() if device is None else device
    rates = [rate] + [candidate for candidate in (48000, 44100) if candidate != rate]
    for candidate in rates:
        frames_wanted = max(1, int(round(block * float(candidate) / float(rate))))
        try:
            stream = sounddevice.InputStream(samplerate=candidate, channels=1,
                                             dtype="int16", device=device)
            stream.start()
        except Exception:
            continue
        try:
            while True:
                frames, _overflow = stream.read(frames_wanted)
                if candidate != rate:
                    frames = resample(frames, candidate, rate)
                yield frames
        finally:
            for closer in (getattr(stream, "stop", None), getattr(stream, "close", None)):
                if callable(closer):
                    try:
                        closer()
                    except Exception:
                        pass
        return
    raise RuntimeError("no input device would open at any sample rate")


def record_phrase(max_seconds: float = MAX_PHRASE, rate: int = SAMPLE_RATE,
                  silence: float = PAUSE, floor: int = 3, wait: float = 0.0,
                  blocks=None, output=None, stream=None,
                  on_partial=None, interrupt=None,
                  interrupt_level: int = INTERRUPT_LEVEL,
                  should_stop=None, on_level=None, end_early=None) -> Tuple[bytes, int, str]:
    """One spoken phrase: it ends when he stops talking, not when a timer does.

    Sound is read in tenths of a second. The first third of a second is the room
    itself, and what it hears sets the level that counts as speech, so a hum, a
    fan or a door does not hold the phrase open and a quiet voice is still heard.
    After speech has begun, the phrase ends once ``silence`` seconds pass below
    that level, or at ``max_seconds``, whichever comes first. ``wait`` is how long
    to wait for speech to begin at all: nothing said in that time comes back
    empty, which is how a silent microphone is told apart from a broken one.

    ``output`` is the watcher for what the speakers are playing, and it is what
    keeps the machine's own voice out of his phrase. The microphone is not
    opened until the output has been quiet for a moment, and a block of sound
    that is only the output played back is dropped instead of being transcribed.
    It fails open: a machine where the output cannot be measured listens exactly
    as it always did.

    ``stream`` is the streaming recogniser, when this machine has one. Every
    block that counts as his is fed to it as it arrives, so the words are being
    worked out while he is still speaking rather than after he stops.
    ``on_partial`` is given each new reading of the sentence so far. Neither is
    required: with no stream this records exactly as it always did.

    ``interrupt`` is what turns this into an ear that hears him over the answer.
    With it set, the microphone is not held shut while the speakers play: every
    block that is not the machine played back is his, and after two of them in a
    row - a fifth of a second - ``interrupt`` is called, which is what stops the
    answer mid-sentence. Only live listening passes it. Dictate and press-to-talk
    pass nothing and behave exactly as they did.

    ``on_level`` is given the loudness of every block as it arrives, and nought
    when the microphone closes. That is what the meter on the window shows, so
    what he sees moving is the room and his own voice, not a decoration.

    ``end_early`` is asked after every block whether the phrase is already
    known. It is how a reading that has stopped changing ends the phrase where
    it stands, instead of waiting out the quiet.
    """
    try:
        import numpy
    except Exception:
        return b"", 0, ("the microphone cannot be read because the hearing engine is not "
                        "in this copy of the program yet. Press Install hearing.")
    from . import machinevoice

    if output is None:
        output = machinevoice.watcher()
    # The machine is talking: wait for it to stop, but never for long, and never
    # in a way that could leave the microphone shut for good. When he is being
    # listened to over the answer, this wait is the one thing that must not
    # happen: the whole point is to hear him while it speaks.
    listening_over_the_answer = interrupt is not None
    if output is not None and not listening_over_the_answer:
        output.wait_until_quiet(machinevoice.QUIET_SECONDS + 1.8)
    dropped = 0
    block = max(1, int(rate * 0.1))
    pieces = []
    loudest = 0
    speech_seen = 0.0
    quiet_run = 0.0
    spoken_for = 0.0
    quiet_at_start = 0.0
    heard_over_it = 0
    interrupted = False
    room = 0
    threshold = max(1, int(floor))
    source = blocks if blocks is not None else None
    microphone = None
    try:
        if source is None:
            source = _microphone_blocks(rate, block)
        for frames in source:
            if should_stop is not None and should_stop():
                # The window is closing: stop recording now rather than at the
                # end of the phrase, so nothing of ours is left listening.
                break
            array = numpy.asarray(frames).reshape(-1)
            if array.size == 0:
                break
            if output is not None and output.machine_talking():
                # The speakers are playing something. If what the microphone
                # hears is that same sound arriving late, it is the machine and
                # not him: it is dropped, and it does not count as speech, so a
                # screen reader cannot hold a phrase open or end one either.
                #
                # Before dropping it, the machine's copy is subtracted from the
                # block where the fit is strong enough to trust. That is the case
                # he complained about: talking while the screen reader reads.
                # The block is then what is left of him, and only when nothing
                # audible is left is it dropped as before. A weak fit subtracts
                # nothing and the old rule stands, so this can only help.
                reference = output.reference()
                if reference is not None:
                    cleaned = machinevoice.subtract_the_machine(array, reference)
                    if cleaned is not None:
                        array = cleaned
                        if machinevoice.level_of(array) < machinevoice.AUDIBLE_LEVEL:
                            dropped += 1
                            continue
                    elif machinevoice.looks_like_the_machine(array, reference):
                        dropped += 1
                        continue
            pieces.append(array)
            if stream is not None:
                # Handed over as it arrives: this is what makes the words ready
                # by the time he stops instead of a second afterwards.
                heard_so_far = stream.feed(array)
                if on_partial is not None and heard_so_far:
                    try:
                        on_partial(heard_so_far)
                    except Exception:
                        pass
            peak = int(abs(array).max()) if array.size else 0
            loudest = max(loudest, peak)
            level = int(round(min(100.0, peak * 100.0 / 32768.0)))
            if on_level is not None:
                try:
                    on_level(level)
                except Exception:
                    pass
            if (listening_over_the_answer and not interrupted
                    and output is not None and output.machine_talking()):
                # The answer is playing and this block is not the machine
                # played back, so it is him over the top of it. Two in a row
                # and the answer stops where it is.
                if level >= interrupt_level:
                    heard_over_it += 1
                    if heard_over_it >= INTERRUPT_BLOCKS:
                        interrupted = True
                        try:
                            interrupt()
                        except Exception:
                            pass
                else:
                    heard_over_it = 0
            spoken_for += block / float(rate)
            if spoken_for <= CALIBRATION and not speech_seen and not listening_over_the_answer:
                # The room, not him: this sets what counts as speech here.
                room = max(room, level)
                threshold = max(int(floor), min(70, room + 8))
                if level >= threshold:
                    speech_seen += block / float(rate)
                continue
            if level >= threshold:
                speech_seen += block / float(rate)
                quiet_run = 0.0
            elif speech_seen:
                quiet_run += block / float(rate)
                if quiet_run >= silence:
                    break
                if stream is not None and stream.ended():
                    # The recogniser heard the end of the sentence itself, which
                    # is a little earlier than the level rule allows.
                    break
            else:
                quiet_at_start += block / float(rate)
                if wait and quiet_at_start >= wait:
                    # Nothing was said in the time allowed, so this is silence,
                    # not a phrase. The sound so far is dropped.
                    return b"", 0, ""
            if spoken_for >= max_seconds:
                break
            if end_early is not None and speech_seen:
                try:
                    done = bool(end_early())
                except Exception:
                    done = False
                if done:
                    # The words are known: stop here rather than waiting out a
                    # quiet that has nothing left to add.
                    break
    except Exception as exc:
        return b"", 0, "the microphone could not be opened: " + str(exc)
    finally:
        if on_level is not None:
            try:
                on_level(0)
            except Exception:
                pass
        closer = getattr(microphone, "close", None)
        if callable(closer):
            try:
                closer()
            except Exception:
                pass
    if not pieces or not speech_seen:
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
        return False, ("the hearing engine is not in this copy of the program yet")
    try:
        import sounddevice  # noqa: F401
    except Exception:
        return False, ("the part that reads the microphone is not in this copy of the "
                       "program yet")
    return True, ""


#: When the last phrase stopped being recorded, on the monotonic clock. The
#: window writes the time from here to the action into its log, so the delay he
#: feels has a number beside it instead of an opinion.
LAST_PHRASE_ENDED: Optional[float] = None


def prewarm(config) -> None:
    """Get both ears ready before the first phrase is spoken into them.

    A model is read from disk the first time it is used, and on a cold start that
    reading is the wait he would hear after his first sentence. Nothing is heard
    here: this only does the reading, in the background, while the window is
    still opening.
    """
    try:
        _load_model(model_size_of(config))
    except Exception:
        pass
    try:
        from . import streaming

        streaming.prewarm(config)
    except Exception:
        pass


def _load_model(size: str, device: str = "cpu", compute: str = "int8"):
    """One faster-whisper model, loaded once and kept.

    A model downloaded by Install hearing lives in the app's own folder and is
    used from there, so nothing is fetched from the network again.
    """
    key = (size, device, compute)
    if key in _LOADED:
        return _LOADED[key]
    from faster_whisper import WhisperModel

    local = os.path.join(model_folder(), size)
    source = local if os.path.isdir(local) and os.listdir(local) else size
    model = WhisperModel(source, device=device, compute_type=compute)
    _LOADED[key] = model
    return model


def samples_from_wav(wav: bytes):
    """The sound in a WAV, as the float array faster-whisper wants.

    The sound is read here, with the standard library, rather than handed to
    faster-whisper as a file. Its own decoder goes through PyAV, and the current
    release of it asks PyAV for an argument PyAV 19 removed, so on a machine
    with the new PyAV every phrase failed with "open() got an unexpected keyword
    argument 'metadata_errors'". Reading the samples here takes that whole path
    out of the way, whatever version of PyAV happens to be installed.
    """
    with wave.open(io.BytesIO(wav), "rb") as handle:
        channels = handle.getnchannels()
        width = handle.getsampwidth()
        rate = handle.getframerate()
        frames = handle.readframes(handle.getnframes())
    # The shape of the sound is checked before anything else is imported, so a
    # recording that is not the form this program makes is refused with a plain
    # reason rather than an ImportError.
    if width != 2:
        raise ValueError("the sound is not in the 16-bit form this program records")
    if rate != SAMPLE_RATE:
        raise ValueError("the sound is at " + str(rate) + " samples a second, not "
                         + str(SAMPLE_RATE))
    import numpy

    array = numpy.frombuffer(frames, dtype="int16").astype("float32") / 32768.0
    if channels > 1:
        array = array.reshape(-1, channels).mean(axis=1)
    return array


def _stream_wins(streamed: str, written: str, spoken: str = "") -> bool:
    """Whether the streaming model's reading is the one to use, not the other one.

    Two things make it the better reading. Either the phrase engine wrote Hindi
    as well, in which case both engines heard Hindi and the streaming model is
    the better Hindi ear. Or the phrase engine wrote nothing usable at all, in
    which case anything is better than nothing.

    What is no longer enough is that the streaming model wrote Devanagari on its
    own. It is a Hindi model: it writes Devanagari for an English sentence too,
    spelling the sound of the words in Hindi letters, and its reading of "open
    unigram" is not English and not Hindi. Taking that reading over a correct
    English one is what turned a program name into a word nobody could open.
    """
    if not (streamed or "").strip():
        return False
    if not (written or "").strip():
        return True
    # The streaming model is a Hindi model. It is only allowed to overrule the
    # phrase engine when the phrase engine heard Hindi as well, or when the
    # phrase engine wrote Hindi letters. Every other language - German, Tamil,
    # Spanish, anything - keeps the phrase engine's reading, which is the one
    # that can actually write that language. This is the rule that stops a
    # sentence in another language being read as invented Hindi.
    if (spoken or "").strip().lower() == "hi":
        return True
    try:
        from . import hinglish

        return bool(hinglish.has_devanagari(written))
    except Exception:
        return False


def transcribe_local(wav: bytes, language: Optional[str] = None, size: str = "small",
                     device: str = "cpu", compute: str = "int8",
                     hint: Optional[str] = None,
                     hotwords: Optional[str] = None) -> Hearing:
    """Words from WAV bytes, through faster-whisper on this computer.

    ``hint`` is the line of names put in front of the model before it listens:
    the programs and screen readers he says, which no recogniser has ever seen
    written down. It is context for one phrase only - it is never carried to
    the next one - so a name hinted here cannot leak into a later sentence.
    """
    if not wav:
        return Hearing(engine=ENGINE_LOCAL, error="there was no sound to transcribe")
    try:
        model = _load_model(size, device, compute)
    except Exception as exc:
        return Hearing(engine=ENGINE_LOCAL,
                       error="the hearing engine (faster-whisper) could not start. Press "
                             "Install hearing, and if that does not help, tell me.",
                       detail=str(exc))
    try:
        sound = samples_from_wav(wav)
    except Exception as exc:
        return Hearing(engine=ENGINE_LOCAL,
                       error="the sound could not be read: " + str(exc))
    # The sound is conditioned before the model sees it: the rumble and the
    # room taken out, the level brought up. It is not the fix for a raw
    # microphone - the correction layer is - but it is the best sound to start
    # from, and it costs about a tenth of a second.
    sound, notes = ear.improve(sound)
    options = {
        "language": language,
        "vad_filter": True,
        # The quiet at the edges is trimmed and a short pause inside a sentence
        # is kept, so a breath is not a full stop.
        "vad_parameters": {"min_silence_duration_ms": 300, "speech_pad_ms": 150},
        # Each phrase stands alone: the sentence before this one is not context
        # for it. Left on, a phrase said into a quiet room is read as a
        # continuation of whatever came before it, which is one way a name turns
        # into a different word with no sound behind it.
        "condition_on_previous_text": False,
        "beam_size": 5,
    }
    if hint:
        options["initial_prompt"] = hint
    if hotwords:
        # The names and the command words, put in front of the decoder as the
        # words it is most likely to hear. This is the setting that stops
        # "Excel" coming back as something else: the model is told, before it
        # listens, that these are words this speaker says.
        options["hotwords"] = hotwords
    def read_once(settings):
        """One pass over the sound, with whatever settings are asked for."""
        found, said = [], []
        streamed, told = model.transcribe(sound, **settings)
        for segment in streamed:
            text = str(getattr(segment, "text", "") or "").strip()
            if text:
                found.append(text)
            try:
                said.append(math.exp(float(getattr(segment, "avg_logprob", 0.0))))
            except Exception:
                continue
        return " ".join(found).strip(), said, told

    try:
        try:
            text, sureness, info = read_once(options)
        except TypeError:
            # An older engine that has never heard of hotwords. It listens
            # without them rather than failing the phrase.
            options.pop("hotwords", None)
            text, sureness, info = read_once(options)
        if not text and options.get("vad_filter"):
            # A gate that heard nothing is not the same as silence. On a quiet,
            # noisy microphone the voice gate can decide a whole phrase is not
            # speech, and the person is told his words could not be made out
            # when in fact nothing was ever read. So it is tried again, looser,
            # and then not at all, before that is said to him.
            loose = dict(options)
            loose["vad_parameters"] = {"threshold": 0.35, "min_speech_duration_ms": 100,
                                       "min_silence_duration_ms": 300,
                                       "speech_pad_ms": 200}
            text, sureness, info = read_once(loose)
            if text:
                notes.append("the voice gate was passed over, so nothing was lost to it")
        if not text and options.get("vad_filter"):
            plain = dict(options)
            plain["vad_filter"] = False
            text, sureness, info = read_once(plain)
            if text:
                notes.append("the voice gate was passed over, so nothing was lost to it")
    except Exception as exc:
        return Hearing(engine=ENGINE_LOCAL, error=HEARING_FAILED, detail=str(exc))
    confidence = sum(sureness) / len(sureness) if sureness else 0.0
    heard = Hearing(text=text, engine=ENGINE_LOCAL, confidence=round(confidence, 3))
    for note in notes:
        heard.notes.append(note)
    spoken = str(getattr(info, "language", "") or "")
    if spoken:
        heard.language = spoken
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


def transcribe_api(wav: bytes, config, language: Optional[str] = None,
                   hint: Optional[str] = None) -> Hearing:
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
    if hint:
        # The same names the local engine is given, where the address supports
        # it: a hint is the transcription request's own field, and an address
        # that does not know it ignores it.
        parts.append(("--" + boundary + "\r\nContent-Disposition: form-data; name=\"prompt\""
                      "\r\n\r\n" + hint + "\r\n").encode("utf-8"))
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


def hear(config, seconds: Optional[float] = None,
         on_partial: Optional[Callable[[str], None]] = None,
         interrupt: Optional[Callable[[], None]] = None,
         should_stop: Optional[Callable[[], bool]] = None,
         quick: bool = False,
         on_level: Optional[Callable[[int], None]] = None,
         names: bool = True) -> Hearing:
    """One phrase, from the best engine this machine can offer.

    When this machine has the streaming recogniser, it hears the phrase as it is
    spoken, and its reading is used if the phrase-at-a-time engine cannot give
    one. The final words are still the phrase engine's, which is the more
    accurate of the two on a mixed Hindi and English sentence.

    ``quick`` is live listening, where the pause after he stops is time he is
    waiting: the phrase ends as soon as the reading has stopped changing, and
    when that reading is already a command it is the phrase, so nothing runs the
    sound through a second engine to be told what it already knows. Dictate and
    press-to-talk leave it off and behave exactly as they did.

    ``on_level`` is the loudness of the room as it is heard, for the meter.

    ``names`` is the list of words he says, given to the engine before it
    listens and used to put right what comes back. Dictation keeps the hint and
    turns the repair off: what he is typing is his own sentence, and a name put
    right in the middle of it would be the app editing his words.
    """
    from . import hinglish, live, streaming

    hint = vocabulary.prompt(config)
    known = vocabulary.words(config) if names else []
    try:
        from . import correction

        hot = vocabulary.hotwords(config, correction.command_words() if names else ())
    except Exception:
        hot = ""

    def reads_as_a_command(text: str) -> bool:
        """Whether the first word of this is a command the app has."""
        first = (text or "").split()[:1]
        if not first:
            return False
        try:
            from . import correction

            return first[0].strip(vocabulary.PUNCTUATION).lower() in {
                word.lower() for word in correction.command_words()}
        except Exception:
            return False

    def second_ear_allowed() -> bool:
        """Whether the same sound may be heard again in the other language.

        Off in live listening unless it is turned on: he notices the wait every
        time and a mis-hearing only now and then. On for a command said at the
        microphone, where a second and a half buys the right command.
        """
        try:
            value = str(config.get("stt_second_ear") or "auto").strip().lower()
        except Exception:
            value = "auto"
        if value in ("off", "no", "false", "0"):
            return False
        if value in ("on", "yes", "true", "1"):
            return True
        return not quick

    def repaired(heard: Hearing) -> Hearing:
        """The words with what the app knows put right, before anything acts on them.

        The correction layer is the one place this happens (see
        ``assistant.correction``): names, then command words, only where exactly
        one known word fits, and never in dictation - his own text is his.
        """
        if not names or not heard.ok:
            return heard
        try:
            from . import correction

            fixed = correction.correct(heard.text, config, names=known,
                                       use_model=True)
        except Exception:
            return heard
        if not fixed.ok:
            return heard
        heard.text = fixed.text
        if fixed.changes:
            heard.announcement = fixed.spoken_announcement()
        if getattr(fixed, "notice", ""):
            heard.announcement = ((heard.announcement + " ") if heard.announcement else "") \
                + fixed.notice
            heard.notes.append("put right: " + ", ".join(
                was + " as " + now for was, now in fixed.changes[:4]))
        if fixed.uncertain:
            heard.uncertain = True
            heard.notes.append("could not decide: " + ", ".join(
                was + " could be " + " or ".join(options[:2])
                for was, options in fixed.uncertain[:3]))
        return heard

    def record(**options):
        """Record one phrase, telling the caller when the microphone is really open.

        The flag the window keeps is what stops the voice speaking over him, so
        it has to cover the microphone and nothing else: setting it up for the
        streaming model is not listening, and holding it during that would mute
        the app for a second for no reason.
        """
        return record_phrase(**options)

    #: The reading that has stopped changing. It is kept for the display and for
    #: the log, and it is not acted on: he asked for one clean reading of the
    #: whole phrase rather than a guess at the middle of it, and a two to three
    #: second wait is a fair price for that. The words that are acted on are the
    #: phrase engine's, read after he has finished speaking.
    early = live.EarlyPhrase(reads=live.reads_plainly) if quick else None

    def partial(text: str) -> None:
        """Every reading of the sentence as it arrives: the screen's and the rule's."""
        if early is not None:
            early.feed(text)
        if on_partial is not None:
            try:
                on_partial(text)
            except Exception:
                pass

    def capture(**options):
        """One phrase, with the streaming ear and the early end wired in."""
        global LAST_PHRASE_ENDED
        # Live listening now waits for the same full second of quiet that
        # dictation does: the phrase is over when he has stopped, not when a
        # half-heard reading looks like a command.
        options.setdefault("silence", PAUSE)
        options.setdefault("on_level", on_level)
        options.setdefault("on_partial", partial)
        # Nothing ends the phrase early any more: it ends on the quiet, and the
        # phrase engine reads all of it.
        options.setdefault("end_early", None)
        recorded = record(**options)
        # The microphone has closed: everything after this is the wait he hears,
        # and it is stamped here so that wait can be measured rather than argued.
        LAST_PHRASE_ENDED = time.monotonic()
        return recorded

    def settled(level: int) -> Optional[Hearing]:
        """Always nothing: a settled reading is shown, never acted on.

        It is kept as a function so the call sites do not change shape, and it
        is the one place to look to see that the early answer is gone.
        """
        return None

    choice = wanted_engine(config)
    length = seconds if seconds is not None else seconds_of(config)
    language = language_of(config)
    size = model_size_of(config)
    streamer = streaming.open_streamer(config)

    if choice in ("auto", "faster-whisper"):
        ready, why = local_ready()
        if ready:
            wav, level, error = capture(max_seconds=MAX_PHRASE,
                                        wait=max(1.0, min(30.0, length)),
                                        stream=streamer, interrupt=interrupt,
                                        should_stop=should_stop)
            settled_words = settled(level)
            if settled_words is not None:
                return settled_words
            if error:
                heard = Hearing(engine=ENGINE_LOCAL, error=error, level=level)
            else:
                heard = transcribe_local(wav, language=language, size=size, hint=hint,
                                         hotwords=hot)
                heard.level = level
                streamed = streamer.text() if streamer is not None else ""
                if streamed and _stream_wins(streamed, heard.text, heard.language):
                    # On Hindi the streaming model is the better of the two by a
                    # wide margin: 16% word error against the phrase engine's 63%
                    # with the small model. On English it is the worse one, and
                    # not by a little: it is a Hindi model, so it writes the
                    # sounds of an English name as Hindi letters - "open unigram"
                    # comes back as something that is not a word in any language.
                    # That reading used to be taken whenever it was written in
                    # Devanagari, which is every time, so a correct English
                    # reading was thrown away and the app acted on the Hindi
                    # model's guess at it. Which one is used is decided in one
                    # place, _stream_wins, by whether the phrase engine wrote
                    # Hindi too.
                    heard = Hearing(text=streamed, engine=ENGINE_STREAM,
                                    fallback=not heard.ok)
                    heard.level = level
                heard = repaired(heard)
                if second_ear_allowed() and heard.ok and not reads_as_a_command(heard.text):
                    # The phrase was heard, but nothing in it is a command. The
                    # usual reason is that the engine guessed the language
                    # wrong and wrote an English command in Hindi letters, or a
                    # Hindi sentence in Latin ones. So the same sound is heard
                    # again with the language forced the other way, and the
                    # second reading is used only if it is a command. Nothing is
                    # invented: it is the same audio, read twice.
                    hindi = (str(heard.language or "").startswith("hi")
                             or hinglish.has_devanagari(heard.text))
                    other = "en" if hindi else "hi"
                    again = transcribe_local(wav, language=other, size=size,
                                             hint=hint, hotwords=hot)
                    again.level = level
                    again = repaired(again)
                    if again.ok and reads_as_a_command(again.text):
                        again.notes.append(
                            "heard again as " + ("English" if other == "en" else "Hindi")
                            + ", because the first reading was not a command")
                        heard = again
            if heard.ok or choice == "faster-whisper":
                return heard
            first_error = heard.error
        else:
            first_error = why
            if streamer is not None:
                wav, level, error = capture(max_seconds=MAX_PHRASE,
                                            wait=max(1.0, min(30.0, length)),
                                            stream=streamer, interrupt=interrupt,
                                            should_stop=should_stop)
                if not error and streamer.text():
                    heard = Hearing(text=streamer.text(), engine=ENGINE_STREAM,
                                    fallback=True)
                    heard.level = level
                    return heard
    else:
        first_error = ""

    if choice in ("auto", "api"):
        ready, why = api_ready(config)
        if ready:
            wav, level, error = record_phrase(max_seconds=MAX_PHRASE,
                                              wait=max(1.0, min(30.0, length)))
            if error:
                heard = Hearing(engine=ENGINE_API, error=error, level=level)
            else:
                heard = transcribe_api(wav, config, language=language, hint=hint)
                heard.level = level
                heard = repaired(heard)
            if heard.ok or choice == "api":
                return heard
            if not first_error:
                first_error = heard.error
        elif not first_error:
            first_error = why

    if choice == "windows":
        return Hearing(error="The Windows speech recogniser is no longer used for listening, "
                             "because it does not understand an accent well enough. "
                       + (engine_missing_message() or "")
                       + " Nothing is listening.")

    return Hearing(error=(first_error or "no speech engine is available on this machine")
                   + " Nothing is listening. Install the hearing engine, or set a "
                     "speech-to-text API in the settings.")


def describe(config) -> str:
    """One line about how hearing will work here, for `doctor` and the window."""
    from . import streaming

    stream_line = ""
    if streaming.available()[0] and streaming.installed(config):
        stream_line = (" The streaming Hindi model hears the sentence as he speaks it, "
                       "and its words are used when he is speaking Hindi.")
    ready, why = local_ready()
    if ready:
        installed = installed_models(config)
        return ("Hearing uses faster-whisper on this computer, the "
                + model_size_of(config) + " model, in the language of each phrase, with "
                + (", ".join(installed) if installed else "no model downloaded yet")
                + ". " + vocabulary.describe(config) + stream_line)
    api, api_why = api_ready(config)
    if api:
        return ("Hearing uses the speech-to-text API at " + str(config.get("stt_api_url"))
                + ", because the engine is not installed here: " + why)
    return ("Hearing is not available yet: " + why + "; and " + api_why
            + ". The Windows speech recogniser is no longer used, so nothing is listening "
              "until one of those two is set up.")


# ------------------------------------------------------------------ installing

#: The model faster-whisper downloads, by size. "small" is the default: it is
#: the one that copes with an accent without needing a big machine.
MODEL_REPOS = {
    "tiny": "Systran/faster-whisper-tiny",
    "base": "Systran/faster-whisper-base",
    "small": "Systran/faster-whisper-small",
    "medium": "Systran/faster-whisper-medium",
    "large-v3": "Systran/faster-whisper-large-v3",
}

#: About how big each model is on disk, so the person knows before it starts.
MODEL_SIZES = {"tiny": "about 75 MB", "base": "about 145 MB", "small": "about 480 MB",
               "medium": "about 1.5 GB", "large-v3": "about 3 GB"}


def engine_present() -> bool:
    """Whether the hearing engine itself is part of this copy of the program."""
    try:
        import faster_whisper  # noqa: F401
    except Exception:
        return False
    return True


def microphone_present() -> bool:
    """Whether the microphone can be read at all."""
    try:
        import sounddevice  # noqa: F401
    except Exception:
        return False
    return True


def can_listen(config) -> bool:
    """Whether listen can actually hear anything on this machine.

    Every place that offers the microphone asks this one question - the listen
    command, the mic command, the settings switch and the window - so none of
    them can promise listening while another says the engine is missing.
    """
    return engine_present() or bool(api_ready(config)[0])


def engine_missing_message() -> str:
    """Why the engine is not here, in plain words, with what to do instead."""
    if not engine_present():
        return ("The hearing engine is not in this copy of the program yet. Press Install "
                "hearing and I will download and set it up here, with no command line and "
                "nothing for you to type.")
    if not microphone_present():
        return ("The hearing engine is here, but the part that reads the microphone is not. "
                "Press Install hearing and I will fetch it.")
    return ""


#: The packages the hearing engine is made of, in the order they are fetched.
ENGINE_PACKAGES = ("numpy", "ctranslate2", "tokenizers", "huggingface_hub", "onnxruntime",
                   "av", "sounddevice", "faster_whisper")


def engine_folder(config=None) -> str:
    """Where the app keeps the hearing engine it fetched for itself."""
    return os.path.join(os.path.dirname(model_folder(config)), "engine")


def _platform_tag() -> str:
    """The wheel tag for this machine, so the right build is fetched."""
    major, minor = sys.version_info[0], sys.version_info[1]
    python = "cp" + str(major) + str(minor)
    if sys.platform.startswith("win"):
        machine = "win_amd64" if sys.maxsize > 2 ** 32 else "win32"
    elif sys.platform == "darwin":
        machine = "macosx_11_0_arm64" if platform.machine() == "arm64" else "macosx_10_9_x86_64"
    else:
        machine = ("manylinux_2_17_aarch64" if platform.machine() in ("aarch64", "arm64")
                   else "manylinux_2_17_x86_64")
    return python + "-" + python + "-" + machine


def _wheel_url(name: str, tag: str) -> Tuple[str, str]:
    """The address of the right wheel for this machine, and its file name."""
    request = urllib.request.Request("https://pypi.org/pypi/" + name + "/json",
                                     headers={"Accept": "application/json"})
    with urllib.request.urlopen(request, timeout=60) as response:
        data = json.loads(response.read().decode("utf-8", "replace"))
    files = (data.get("urls") or [])
    if not files:
        releases = data.get("releases") or {}
        version = str((data.get("info") or {}).get("version") or "")
        files = releases.get(version) or []
    best = ""
    fallback = ""
    for item in files:
        filename = str(item.get("filename") or "")
        if not filename.endswith(".whl"):
            continue
        if tag in filename:
            best = filename
            break
        if "py3-none-any" in filename or "py2.py3-none-any" in filename:
            fallback = filename
    chosen = best or fallback
    if not chosen:
        raise OSError("no build of " + name + " for this system")
    for item in files:
        if str(item.get("filename")) == chosen:
            return str(item.get("url")), chosen
    raise OSError("no build of " + name + " for this system")


def install_packages(config=None, progress=None) -> Tuple[bool, str]:
    """Fetch and unpack the hearing engine into the app's own folder.

    A wheel is a zip file: it is downloaded and unpacked, and the folder is put
    on the import path. Nothing is installed system-wide, no pip is run, and
    nothing has to be typed on a command line.
    """
    say = progress or (lambda _line: None)
    folder = engine_folder(config)
    tag = _platform_tag()
    say("Fetching the hearing engine for this computer. This happens once.")
    try:
        os.makedirs(folder, exist_ok=True)
    except OSError as exc:
        return False, "The hearing engine's folder could not be made: " + str(exc)
    for name in ENGINE_PACKAGES:
        try:
            url, filename = _wheel_url(name, tag)
            say("Fetching " + name + ".")
            with urllib.request.urlopen(url, timeout=300) as response:
                blob = response.read()
            target = os.path.join(folder, filename)
            with open(target, "wb") as stream:
                stream.write(blob)
            with zipfile.ZipFile(target) as archive:
                archive.extractall(folder)
        except Exception as exc:
            return False, ("The hearing engine could not be fetched: " + str(exc)
                           + ". There may be no build of it for this system. The "
                             "speech-to-text API in the settings works instead.")
    if folder not in sys.path:
        sys.path.insert(0, folder)
    say("The hearing engine is fetched. Now the model it reads.")
    return True, ""


def model_folder(config=None) -> str:
    """Where the downloaded models live, beside the settings and notes."""
    try:
        if config is not None and getattr(config, "path", None) is not None:
            base = os.path.join(str(config.path.parent), "models")
        else:
            base = os.path.join(os.path.expanduser("~"), ".all-in-one-assistant", "models")
    except Exception:
        base = os.path.join(os.path.expanduser("~"), ".all-in-one-assistant", "models")
    return base


def install_engine(config=None, progress=None, size: str = "") -> str:
    """Download the model the engine needs, saying how far along it is.

    The engine's own code is part of the program; what is downloaded here is the
    model it reads, into the app's own folder. Nothing is installed with pip and
    nothing has to be typed on a command line.

    The model is the one chosen in the settings. That default used to be "small"
    here, which quietly overrode the choice: the settings said base or medium,
    and small was downloaded anyway, so the model he picked was the one that was
    left out. An empty size means "the one he chose".
    """
    say = progress or (lambda _line: None)
    if not engine_present() or not microphone_present():
        worked, why = install_packages(config, progress=say)
        if not worked:
            return why
        say("The hearing engine is ready.")
    chosen = (size or model_size_of(config) or "small").strip()
    repo = MODEL_REPOS.get(chosen, MODEL_REPOS["small"])
    folder = os.path.join(model_folder(config), chosen)
    if os.path.isdir(folder) and os.listdir(folder):
        return "The " + chosen + " hearing model is already installed in " + folder + "."
    say("Downloading the " + chosen + " hearing model, " + MODEL_SIZES.get(chosen, "a few "
        "hundred megabytes") + ". This is the only download; it happens once.")
    try:
        from huggingface_hub import snapshot_download
    except Exception:
        try:
            from faster_whisper.utils import download_model as snapshot_download  # type: ignore
        except Exception:
            return ("The hearing model cannot be downloaded because the downloader is not "
                    "part of this copy of the program. " + missing)
    try:
        os.makedirs(folder, exist_ok=True)
        snapshot_download(repo_id=repo, local_dir=folder, local_dir_use_symlinks=False)
    except Exception as exc:
        return ("The hearing model could not be downloaded: " + str(exc)
                + ". Nothing was changed; the previous engine is still in use.")
    say("The " + chosen + " hearing model is installed.")
    return ("The " + chosen + " hearing model is installed in " + folder + ". Hearing will "
            "use it from now on, on this computer, with no network.")


def installed_models(config=None) -> List[str]:
    """Which hearing models are already on this machine."""
    root = model_folder(config)
    found: List[str] = []
    try:
        for name in sorted(os.listdir(root)):
            if os.path.isdir(os.path.join(root, name)) and os.listdir(os.path.join(root, name)):
                found.append(name)
    except OSError:
        return []
    return found
