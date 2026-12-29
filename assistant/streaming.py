"""The ear that hears him while he is still speaking.

The phrase-at-a-time engine records a whole sentence, waits for the silence that
ends it, and only then works out what was said. That is a second or more of
doing nothing after every sentence, which in a conversation is the difference
between a pause and a wait.

This is a streaming recogniser: the same audio is handed to it in tenths of a
second, and it gives back words while the sentence is still being spoken. The
model is a small Hindi one (icefall Zipformer, 25.8 million parameters, 28 MB in
its int8 build), run through sherpa-onnx, which is ONNX and needs no PyTorch.

Two rules hold here.

It fails open. If the package is not installed, or the model is not downloaded,
or anything at all goes wrong, `open_streamer` returns nothing and the app hears
exactly as it did before. A missing streaming model must never be the reason a
sentence is not heard.

It does not decide what to do with the words. It hands them back, and the rest
of the app treats them the way it treats any other hearing.
"""
from __future__ import annotations

import os
import re
import threading
import urllib.request
from pathlib import Path
from typing import Callable, List, Optional

#: The model, pinned to one revision, so a shipped copy of the app never depends
#: on somebody else's repository staying as it is today.
REPO = "Henil1/indic-lekhan"
REVISION = "d13a34654cf84f5db266d3e36737f9f22e1183f4"

#: The int8 build at 320 ms chunks: the low-latency export, and the one whose
#: Hindi word error (16.0%) was measured on conversational speech.
FOLDER = "320ms"
FILES = (
    "encoder.int8.onnx",
    "decoder.int8.onnx",
    "joiner-hi.int8.onnx",
    "tokens.txt",
)

SAMPLE_RATE = 16000

#: What the recogniser is told, so a phrase ends where a person would say it does.
RULE1 = 2.4
RULE2 = 1.2
RULE3 = 20.0


def model_folder(config) -> Path:
    """Where the streaming model lives: beside the settings, not in a cache."""
    try:
        base = Path(config.path).parent
    except Exception:
        base = Path.home() / ".all-in-one-assistant-pro"
    return base / "models" / "indic-lekhan" / FOLDER


def file_url(name: str) -> str:
    return ("https://huggingface.co/" + REPO + "/resolve/" + REVISION + "/"
            + FOLDER + "/" + name)


def installed(config) -> bool:
    """Whether every file of the model is already here."""
    folder = model_folder(config)
    return all((folder / name).exists() and (folder / name).stat().st_size > 0
               for name in FILES)


def available() -> tuple:
    """Whether this copy of the program can stream at all, and why not if it cannot."""
    try:
        import sherpa_onnx  # noqa: F401
    except Exception as exc:
        return False, "the streaming recogniser is not installed: " + str(exc)
    return True, ""


def download(config, fetch: Optional[Callable[[str, str], None]] = None) -> str:
    """Fetch the model once. Returns a sentence about what happened.

    The files are small (about 28 MB together) and are fetched only when the
    streaming ear is first used, so a copy of the app that never uses it carries
    nothing extra.
    """
    folder = model_folder(config)
    folder.mkdir(parents=True, exist_ok=True)
    for name in FILES:
        target = folder / name
        if target.exists() and target.stat().st_size > 0:
            continue
        part = folder / (name + ".part")
        try:
            if fetch is not None:
                fetch(file_url(name), str(part))
            else:
                with urllib.request.urlopen(file_url(name), timeout=60) as answer:
                    with open(part, "wb") as handle:
                        while True:
                            chunk = answer.read(1 << 16)
                            if not chunk:
                                break
                            handle.write(chunk)
            os.replace(part, target)
        except Exception as exc:
            try:
                part.unlink()
            except OSError:
                pass
            return ("The streaming model could not be downloaded: " + str(exc)
                    + ". Listening carries on with the phrase-at-a-time engine.")
    return "The streaming model is ready."


#: The model writes its own bookkeeping into the words: a language tag in front
#: of every sentence, and the markers for the start and end of one. None of that
#: is anything he said, so none of it is passed on.
MARKER = re.compile(r"<[^>]{0,12}>")
LANGUAGE_TAG = re.compile(r"^\s*(?:hi|ta|te|ur)>+\s*")


def clean(text: str) -> str:
    """The words, without the model's own bookkeeping."""
    line = MARKER.sub(" ", text or "")
    line = LANGUAGE_TAG.sub("", line)
    line = line.replace("<", " ").replace(">", " ")
    return " ".join(line.split())


class Streamer:
    """One recogniser, fed sound as it arrives, giving back words as it goes."""

    def __init__(self, recognizer, rate: int = SAMPLE_RATE) -> None:
        self.recognizer = recognizer
        self.rate = rate
        self.stream = recognizer.create_stream()
        self._text = ""

    def feed(self, samples) -> str:
        """Take a block of sound, and answer with everything heard so far."""
        try:
            import numpy

            array = numpy.asarray(samples)
            if array.dtype != numpy.float32:
                # The microphone hands over 16-bit samples; the model wants them
                # between -1 and 1.
                array = array.astype("float32") / 32768.0
            self.stream.accept_waveform(self.rate, array)
            while self.recognizer.is_ready(self.stream):
                self.recognizer.decode_stream(self.stream)
            self._text = clean(str(self.recognizer.get_result(self.stream) or ""))
        except Exception:
            # A recogniser that fails mid-sentence must not take the microphone
            # with it: what was heard so far is kept, and the phrase still ends.
            pass
        return self._text

    def text(self) -> str:
        return self._text

    def ended(self) -> bool:
        """Whether the recogniser itself heard the end of the sentence."""
        try:
            return bool(self.recognizer.is_endpoint(self.stream))
        except Exception:
            return False

    def reset(self) -> None:
        try:
            self.recognizer.reset(self.stream)
        except Exception:
            pass
        self._text = ""


def build(folder: Path, threads: int = 2):
    """The recogniser itself, from the files on disk."""
    import sherpa_onnx

    return sherpa_onnx.OnlineRecognizer.from_transducer(
        tokens=str(Path(folder) / "tokens.txt"),
        encoder=str(Path(folder) / "encoder.int8.onnx"),
        decoder=str(Path(folder) / "decoder.int8.onnx"),
        joiner=str(Path(folder) / "joiner-hi.int8.onnx"),
        num_threads=threads,
        sample_rate=SAMPLE_RATE,
        feature_dim=80,
        decoding_method="greedy_search",
        enable_endpoint_detection=True,
        rule1_min_trailing_silence=RULE1,
        rule2_min_trailing_silence=RULE2,
        rule3_min_utterance_length=RULE3,
    )


#: The recogniser is read from files on disk, and that reading is the slowest
#: part of a phrase - longer than the phrase itself on a cold start. It is built
#: once and kept; every phrase gets its own stream, which is what carries the
#: sound and the words heard so far.
_RECOGNISERS: Dict[Tuple[str, int], object] = {}
_RECOGNISER_LOCK = threading.Lock()


def recognizer_for(config, threads: int = 2):
    """The recogniser for this machine, built on the first call and then reused."""
    folder = model_folder(config)
    key = (str(folder), int(threads))
    with _RECOGNISER_LOCK:
        kept = _RECOGNISERS.get(key)
        if kept is None:
            kept = build(folder, threads=threads)
            _RECOGNISERS[key] = kept
        return kept


def open_streamer(config, threads: int = 2) -> Optional[Streamer]:
    """A streaming ear, or nothing at all when this machine cannot have one."""
    ready, _why = available()
    if not ready:
        return None
    if not installed(config):
        return None
    try:
        return Streamer(recognizer_for(config, threads=threads))
    except Exception:
        return None


def prewarm(config, threads: int = 2) -> bool:
    """Read the recogniser in before the first phrase, so that phrase is not slow.

    Nothing is heard here and nothing is decided: it is the file reading and the
    memory that would otherwise happen while he is already talking. When this
    machine cannot have a streaming ear it does nothing and says so.
    """
    return open_streamer(config, threads=threads) is not None


def describe(config) -> str:
    """One line for `doctor`: whether the streaming ear is ready here."""
    ready, why = available()
    if not ready:
        return "Streaming hearing is not available: " + why
    if not installed(config):
        return ("Streaming hearing is installed but its model is not downloaded yet; "
                "it is fetched the first time it is used.")
    return ("Streaming hearing is ready: the Hindi model at "
            + str(model_folder(config)) + ", words arriving while he speaks.")
