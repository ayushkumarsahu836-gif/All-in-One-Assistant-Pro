#!/usr/bin/env python3
"""Check, on this machine, the defects he reported before the reel.

He said File Explorer does not open, the weather does not work, Cohere and
NVIDIA models are missing, models that were left out are not installed, and
dictation speaks while he dictates. Each of those is checked here against this
build, as far as this machine can check it, and each line says which of the
three it is:

    OK            it works here, and how it was proven
    BROKEN        it does not work here, and what happened
    NOT CHECKED   this machine cannot check it, and why

Run it with no arguments: python tools/check_defects.py
It exits non-zero if anything is BROKEN.
"""
from __future__ import annotations

import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from assistant import ai, catalog, dictation, hearing, weather, winutil  # noqa: E402
from assistant.commands import load_all  # noqa: E402

RESULTS = []


def record(name: str, verdict: str, detail: str) -> None:
    RESULTS.append((name, verdict, detail))
    print(verdict + ": " + name + " - " + detail)


def processes(name: str) -> int:
    """How many processes of this name are running, without needing psutil."""
    if not winutil.is_windows():
        return 0
    try:
        out = winutil.run_powershell(
            "(Get-Process -Name " + name + " -ErrorAction SilentlyContinue | Measure-Object).Count",
            timeout=30)[1]
        return int("".join(ch for ch in (out or "") if ch.isdigit()) or 0)
    except Exception:
        return 0


def check_file_explorer() -> None:
    """The one he said does not open, with no mocks between him and the program."""
    from assistant.commands.apps import open_app

    if not winutil.is_windows():
        record("File Explorer", "NOT CHECKED", "this is not Windows")
        return
    path = winutil.find_program("explorer.exe")
    if not path or not os.path.isfile(path):
        record("File Explorer", "BROKEN",
               "explorer.exe was not found anywhere: " + winutil.not_found_message("explorer.exe"))
        return
    before = processes("explorer")
    worked, message = open_app("file explorer")
    time.sleep(4)
    after = processes("explorer")
    if not worked:
        record("File Explorer", "BROKEN", message)
        return
    record("File Explorer", "OK",
           path + "; " + message + "; explorer processes " + str(before) + " before, "
           + str(after) + " after")


def check_weather() -> None:
    """A real call to the service, in the place the settings name."""
    place = "Bhubaneswar"
    try:
        said = weather.describe(place)
    except Exception as exc:
        message = str(exc)
        if "network" in message.lower() or "could not reach" in message.lower():
            record("Weather", "NOT CHECKED", "the network here could not reach the service: "
                   + message)
        else:
            record("Weather", "BROKEN", message)
        return
    if "degree" not in said.lower():
        record("Weather", "BROKEN", "it answered without a temperature: " + said)
        return
    record("Weather", "OK", said)


def check_models() -> None:
    """The two providers he said were missing, and the models under them."""
    for provider in ("cohere", "nvidia"):
        if provider not in ai.PROVIDERS:
            record(provider.capitalize() + " models", "BROKEN",
                   "the provider is not in the list the settings offer")
            continue
        names = [name for name, _label in catalog.DOCUMENTED.get(provider, [])]
        if not names:
            record(provider.capitalize() + " models", "BROKEN",
                   "the provider is listed but it has no models under it")
            continue
        record(provider.capitalize() + " models", "OK",
               ai.PROVIDERS[provider] + "; " + str(len(names)) + " models, first "
               + names[0])


def check_model_install() -> None:
    """A model that was chosen in the settings is the one that gets installed."""
    wanted = "base"
    asked = {}

    class Config:
        path = os.path.join(os.path.expanduser("~"), ".aio-defect-check", "config.json")

        def get(self, key, default=None):
            return {"stt_model": wanted}.get(key, default)

    def fake_download(repo_id="", **_kwargs):
        asked["repo"] = repo_id

    import assistant.hearing as hearing_module

    original = sys.modules.get("huggingface_hub")
    try:
        import types

        module = types.ModuleType("huggingface_hub")
        module.snapshot_download = fake_download
        sys.modules["huggingface_hub"] = module
        original_present = hearing_module.engine_present
        original_mic = hearing_module.microphone_present
        hearing_module.engine_present = lambda: True
        hearing_module.microphone_present = lambda: True
        try:
            said = hearing_module.install_engine(Config())
        finally:
            hearing_module.engine_present = original_present
            hearing_module.microphone_present = original_mic
    finally:
        if original is not None:
            sys.modules["huggingface_hub"] = original
        else:
            sys.modules.pop("huggingface_hub", None)
    repo = asked.get("repo", "")
    if wanted not in repo:
        record("The model that was chosen", "BROKEN",
               "it asked for " + (repo or "nothing") + " when the settings said " + wanted
               + ": " + said)
        return
    record("The model that was chosen", "OK", "the settings said " + wanted
           + " and it asked for " + repo)


def check_dictation_is_silent() -> None:
    """Nothing is said while the microphone is open for a dictation."""
    state = {}

    class Speaker:
        enabled = True

        def stop(self):
            state["stopped"] = True

        def say(self, words):
            state.setdefault("said", []).append(words)

    speaker = Speaker()

    class Context:
        config = None

    Context.speaker = speaker

    def ears(_config):
        # This runs with the microphone open: anything spoken now is spoken over
        # him, and lands in the transcript.
        state["enabled_while_open"] = speaker.enabled
        return hearing.Hearing(text="time", engine=hearing.ENGINE_LOCAL)

    dictation.capture(Context(), hear=ears, mic=None, cue=lambda: None)
    if state.get("enabled_while_open"):
        record("Dictation speaks while he dictates", "BROKEN",
               "the voice was still on while the microphone was open")
        return
    if not state.get("stopped"):
        record("Dictation speaks while he dictates", "BROKEN",
               "the voice was not stopped before the microphone opened")
        return
    record("Dictation speaks while he dictates", "OK",
           "the voice is stopped and switched off for as long as the microphone is open")


def main() -> int:
    load_all()
    check_file_explorer()
    check_weather()
    check_models()
    check_model_install()
    check_dictation_is_silent()
    broken = [name for name, verdict, _detail in RESULTS if verdict == "BROKEN"]
    unchecked = [name for name, verdict, _detail in RESULTS if verdict == "NOT CHECKED"]
    print("")
    print(str(len(RESULTS)) + " defects checked: " + str(len(RESULTS) - len(broken)
                                                         - len(unchecked)) + " OK, "
          + str(len(broken)) + " broken, " + str(len(unchecked)) + " not checkable here.")
    if broken:
        print("Still broken: " + ", ".join(broken))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
