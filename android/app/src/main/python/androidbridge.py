"""The phone's way into the assistant.

Android has its own screen and its own voice, so this module never opens the
PySide6 window and never asks Windows to speak. Everything else is the same
code: it builds the same context the console builds, runs the same line through
the same parser, and hands back the same words. The phone and the desktop
answer from one brain, so a fix made for one is a fix for both.

Kotlin calls three things: start(), run() and catalog(). Everything crossing the
bridge is JSON, because that is what both sides read without guessing.
"""
from __future__ import annotations

import json
import os
from typing import Tuple
from pathlib import Path

#: Everything the running app keeps, so a run of a command can be traced.
_state = {"context": None, "out": [], "opened": "", "started": False, "here": {}}


class NeedsAnAnswer(Exception):
    """A command asked a question the phone has no way to ask yet."""


def _collect(text) -> None:
    """Catch what a command says beside its answer, the way the console shows it."""
    _state["out"].append(str(text))


def _cannot_ask(prompt: str = "") -> str:
    raise NeedsAnAnswer(
        "This one asks a question before it acts, and the phone app cannot ask it yet, "
        "so nothing was changed. Run it on the computer instead.")


def _trap_browser() -> None:
    """Opening a page belongs to the phone, so keep the address and let Kotlin open it."""
    import webbrowser

    def _open(url, *args, **kwargs):
        _state["opened"] = str(url)
        return True

    webbrowser.open = _open
    webbrowser.open_new = _open
    webbrowser.open_new_tab = _open


def start(data_dir: str) -> str:
    """Build the assistant inside the app's own folder and report what it is."""
    data = Path(str(data_dir))
    data.mkdir(parents=True, exist_ok=True)
    # Everything the assistant writes lands in the app's private storage, which
    # is the phone's answer to the home folder the desktop uses.
    os.environ["XDG_CONFIG_HOME"] = str(data)
    os.environ["HOME"] = str(data)
    # Windows decides where settings live from APPDATA rather than HOME, so that
    # is pinned as well: everything this app keeps belongs in its own folder, and
    # the phone must never read a machine-wide file that happens to exist.
    os.environ["APPDATA"] = str(data)
    # The Python inside the app runs on Linux, so it has to be told it is the
    # phone: without this an update check would offer a desktop Linux program.
    os.environ["ALLINONE_PLATFORM"] = "android"
    _trap_browser()

    from assistant import __version__
    from assistant.cli import build_context
    from assistant.commands import load_all
    from assistant.config import Config

    load_all()
    config = Config.load()
    _state["context"] = build_context(config, out=_collect, input_func=_cannot_ask)
    # The log folder is made here, at start-up, before any command can run: the
    # desktop does this in main(), which the phone never reaches, so without this
    # the folder would only appear after the first command. His spoken words go
    # into that file, so only this app may read it.
    try:
        from assistant import __version__, applog

        _log_folder = applog.folder_for(config)
        applog.started(_log_folder, __version__)
        os.chmod(_log_folder, 0o700)
        for _older in _log_folder.glob(applog.NAME + "*"):
            try:
                os.chmod(_older, 0o600)
            except OSError:
                pass
    except Exception:
        pass
    _state["started"] = True
    return json.dumps({
        "version": __version__,
        "config": str(config.path),
        "commands": len(__import__("assistant.registry", fromlist=["registry"]).registry.all()),
    })


def _phone_update(reader=None) -> str:
    """What an update means on a phone: the newer APK, which Android installs.

    The desktop offers a setup program that installs itself. A phone cannot do
    that, so this says which file is for the phone and where it is, instead of
    naming a file the phone could not run.
    """
    from assistant import updates

    kind, tag, link, message = updates.result(reader)
    if kind != "newer":
        return message
    try:
        _tag, name, url, size = updates.file_for_this_machine(reader)
    except updates.NoInstaller as exc:
        return (message + " This release has no file for Android attached to it: "
                + str(exc) + ". The release page is " + updates.RELEASES_PAGE + ".")
    megabytes = round(size / (1024 * 1024), 1) if size else 0
    return (message + " The file for the phone is " + name + ", about " + str(megabytes)
            + " megabytes: " + url + ". Open it on the phone to install it; Android asks "
            "before it replaces this app, and your settings are kept.")


def _use_phone_route(key: str) -> str:
    """Choose the API route for a model no provider serves by its own name.

    The desktop's `use api` rightly refuses a model with no provider line. On the
    phone the row offers the nearest model of the same family instead, so this
    switches to that model and says plainly which one it is.
    """
    stand_in = PHONE_API_SUBSTITUTES.get(key)
    if not stand_in:
        return ""
    identifier, spoken = stand_in
    config = _state["context"].config
    config.set("ai_provider", "openrouter")
    config.set("ai_model", identifier)
    try:
        config.save()
    except OSError as exc:
        return json.dumps({"ok": False, "opened": "", "exit": False,
                           "text": "The setting could not be saved: " + str(exc),
                           "spoken": "The setting could not be saved."})
    text = ("Chosen: " + key + " over the API, which is " + spoken + " (" + identifier
            + ") at OpenRouter, the nearest model of the same family they serve. It is "
            "not the same size as the copy that runs on the phone.")
    return json.dumps({"ok": True, "text": text, "spoken": text,
                       "opened": "", "exit": False})


def run(line: str) -> str:
    """Run one line exactly as typed and hand back what the console would show."""
    if not _state["started"] or _state["context"] is None:
        return json.dumps({"ok": False, "text": "The assistant is still starting.",
                           "spoken": "", "opened": "", "exit": False})
    from assistant.cli import run_line, spoken_text

    _state["out"] = []
    _state["opened"] = ""
    words = str(line).split()
    if len(words) == 1 and words[0].lower() in ("update", "upgrade", "newversion"):
        # Answered here because the desktop's answer ends in a question, and a
        # question the phone cannot ask is a dead end.
        try:
            said = _phone_update()
        except Exception as exc:
            said = ("I could not check for a new version: " + str(exc)
                    + ". Nothing was downloaded.")
        return json.dumps({"ok": True, "text": said, "spoken": said[:600],
                           "opened": "", "exit": False})
    # A weather sentence with no place asks about the phone's own, and the answer
    # says which place that was, or why it had to fall back.
    place_sentence = ""
    if _state.get("here"):
        rewritten, place_sentence = _weather_with_place(str(line))
        line = rewritten

    # A sentence no phrase matched is put to the model, which may name one command
    # from the list and nothing else. The line it names then runs exactly as a
    # typed one would, so validation and the typed confirmation are unchanged.
    understood_by_model = ""
    try:
        from assistant import nlu, registry as registry_module, understanding

        known = registry_module.registry
        if (nlu.interpret(str(line), known) or nlu.resolve(str(line), known)) is None:
            chosen = understanding.understand(str(line), _state["context"].config, known)
            if chosen:
                understood_by_model = chosen[0]
                line = chosen[0] + ((" " + " ".join(chosen[1])) if chosen[1] else "")
    except Exception:
        understood_by_model = ""

    if len(words) >= 3 and words[0].lower() == "use" and words[1].lower() == "api":
        # A model with no provider line of its own: the phone's row offers the
        # nearest one in the same family, so the choice is answered here.
        chosen = " ".join(words[2:]).strip().lower()
        answered = _use_phone_route(chosen)
        if answered:
            return answered
    try:
        result = run_line(str(line), _state["context"])
    except SystemExit:
        return json.dumps({"ok": True, "text": "Closed.", "spoken": "Closed.",
                           "opened": "", "exit": True})
    except NeedsAnAnswer as exc:
        return json.dumps({"ok": False, "text": str(exc), "spoken": str(exc),
                           "opened": "", "exit": False})
    except Exception as exc:  # never let one command take the app down
        text = "That did not work: " + str(exc) + ". Nothing else was changed."
        return json.dumps({"ok": False, "text": text, "spoken": text,
                           "opened": "", "exit": False})

    said = [str(item) for item in _state["out"] if str(item).strip()]
    text = result.text or ""
    # A command that says the same sentence twice - once beside the answer and
    # once as the answer - is read out twice on a phone, so say it once.
    said = [item for item in said
            if item.strip() and not text.strip().startswith(item.strip())]
    if said:
        text = "\n".join(said + ([text] if text else []))
    spoken = spoken_text(result) if result.spoken else ""
    if place_sentence and "weather" in str(line).lower():
        text = (place_sentence + "\n" + text) if text else place_sentence
        spoken = (place_sentence + " " + spoken) if spoken else place_sentence
    if understood_by_model:
        # Said plainly, so a wrong guess is easy to correct: he hears which
        # command his sentence was taken to mean.
        told = "I understood that as " + understood_by_model + "."
        text = (told + "\n" + text) if text else told
        spoken = (told + " " + spoken) if spoken else told
    return json.dumps({
        "ok": bool(result.ok),
        "text": text,
        "spoken": spoken,
        "opened": _state["opened"],
        "exit": bool(result.exit_requested),
    })


def settings() -> str:
    """What the settings screen shows, with the key itself never leaving the app."""
    if _state["context"] is None:
        return json.dumps({})
    config = _state["context"].config
    return json.dumps({
        "provider": str(config.get("ai_provider") or ""),
        "model": str(config.get("ai_model") or ""),
        "base_url": str(config.get("ai_base_url") or ""),
        "role": str(config.get("role") or ""),
        "weight": str(config.get("model_weight") or "light"),
        "key_set": bool(str(config.get("ai_key") or "")),
        "speech_enabled": bool(config.get("speech_enabled")),
        "voice": _voice_engine(),
        "voice_language": _voice_language(config),
        "chatterbox_key_set": bool(str(config.get("chatterbox_api_key") or "")),
    })


def save_settings(payload: str) -> str:
    """Save what the settings screen changed, and say what was saved."""
    if _state["context"] is None:
        return json.dumps({"ok": False, "message": "The assistant is still starting."})
    from assistant import ai

    data = json.loads(payload or "{}")
    config = _state["context"].config
    saved = []
    if "provider" in data:
        provider = str(data["provider"]).strip().lower()
        if provider not in ai.PROVIDERS:
            return json.dumps({"ok": False,
                               "message": provider + " is not a provider this app knows."})
        config.set("ai_provider", provider)
        saved.append("provider")
    for key, name in (("model", "ai_model"), ("base_url", "ai_base_url"),
                      ("role", "role"), ("weight", "model_weight")):
        if key in data:
            config.set(name, str(data[key]).strip())
            saved.append(name)
    if "key" in data and str(data["key"]).strip():
        config.set("ai_key", str(data["key"]).strip())
        saved.append("ai_key")
    if "voice" in data:
        chosen = str(data["voice"]).strip().lower()
        if chosen not in VOICE_ENGINES:
            return json.dumps({"ok": False,
                               "message": "There is no voice called " + chosen + "."})
        # Kept in the phone's own file, not in the assistant's settings: the
        # desktop engine names would make the phone's Python try to speak, and
        # on the phone it is Kotlin that speaks.
        _save_voice(chosen)
        saved.append("phone_voice")
    if "voice_language" in data:
        from assistant import speech

        code = speech.chatterbox_language_code(str(data["voice_language"]))
        if not code:
            return json.dumps({"ok": False,
                               "message": "Chatterbox does not speak that language. "
                                          "It speaks 23, and Hindi is one of them."})
        config.set("chatterbox_language", code)
        saved.append("chatterbox_language")
    if "chatterbox_key" in data and str(data["chatterbox_key"]).strip():
        config.set("chatterbox_api_key", str(data["chatterbox_key"]).strip())
        saved.append("chatterbox_api_key")
    try:
        config.save()
    except OSError as exc:
        return json.dumps({"ok": False, "message": "The settings could not be saved: " + str(exc)})
    return json.dumps({"ok": True, "message": "Saved.", "saved": saved})


#: The voices the phone can actually speak with. Android's own voice is the
#: default; the second is the hosted Chatterbox, fetched and played by Kotlin.
VOICE_ENGINES = ("android", "chatterbox-api")

#: What the hosted service charges, in dollars for a thousand characters, as it
#: publishes it. Kept here so the settings screen can say the cost in his terms.
CHATTERBOX_RATE_PER_1000 = 0.025


def _voice_file() -> Path:
    """Where the phone keeps its own voice choice.

    Not in the assistant's settings file: that list belongs to every platform,
    and a computer has no business carrying a phone's voice. This file sits in
    the app's private folder, readable only by the app.
    """
    return Path(os.environ.get("HOME") or str(Path.home())) / "phone-voice.json"


def _voice_saved() -> dict:
    try:
        loaded = json.loads(_voice_file().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return loaded if isinstance(loaded, dict) else {}


def _voice_engine() -> str:
    """Which voice the phone uses, ignoring anything it cannot do."""
    chosen = str(_voice_saved().get("engine") or "android").strip().lower()
    return chosen if chosen in VOICE_ENGINES else "android"


def _save_voice(engine: str) -> None:
    saved = _voice_saved()
    saved["engine"] = engine
    path = _voice_file()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(saved), encoding="utf-8")
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass


def _voice_language(config) -> str:
    """The Chatterbox language, as one of its own codes."""
    from assistant import speech

    return speech.chatterbox_language_code(str(config.get("chatterbox_language") or "en")) or "en"


def voice() -> str:
    """What the voice setting shows, and everything the player needs but the key.

    The key itself never crosses the bridge; only whether one is set does. The
    address, the character limit and the language come from the same table the
    desktop uses, so the two lines cannot drift apart.
    """
    if _state["context"] is None:
        return json.dumps({})
    from assistant import speech

    config = _state["context"].config
    code = _voice_language(config)
    return json.dumps({
        "engine": _voice_engine(),
        "language": code,
        "language_name": speech.CHATTERBOX_LANGUAGES.get(code, "English"),
        "languages": [{"code": key, "name": name} for key, name in
                      sorted(speech.CHATTERBOX_LANGUAGES.items(), key=lambda item: item[1])],
        "key_set": bool(str(config.get("chatterbox_api_key") or "")),
        # The other Chatterbox route, offered on the phone as the desktop offers
        # it, with the truth about it said in the list itself.
        "local_note": ("Chatterbox downloaded to the phone cannot run here: it needs PyTorch "
                       "and about 3.2 GB of weights, which a phone cannot carry. Choosing it "
                       "leaves the phone's own voice in place, and this is the reason."),
        "url": speech.CHATTERBOX_API_URL,
        "chunk": speech.CHATTERBOX_API_CHUNK,
        "rate_per_1000": CHATTERBOX_RATE_PER_1000,
        "exaggeration": 0.5,
        "cfg_scale": 0.5,
    })


def voice_plan(text: str) -> str:
    """One answer cut into pieces the hosted service accepts, and their cost.

    The desktop's own splitting and language naming are used unchanged, so a
    long reply is cut in the same places on the phone and on the computer.
    """
    if _state["context"] is None:
        return json.dumps({"ok": False, "pieces": [], "language": "english",
                           "characters": 0, "cost": 0.0,
                           "message": "The assistant is still starting."})
    from assistant import speech

    config = _state["context"].config
    pieces = speech.chunks_for_api(str(text or ""))
    characters = sum(len(piece) for piece in pieces)
    return json.dumps({
        "ok": True,
        "pieces": pieces,
        "language": speech.chatterbox_language_name(_voice_language(config)),
        "characters": characters,
        "cost": round(characters / 1000.0 * CHATTERBOX_RATE_PER_1000, 4),
        "key_set": bool(str(config.get("chatterbox_api_key") or "")),
        # Everything the player needs, so it holds no copy of these rules.
        "url": speech.CHATTERBOX_API_URL,
        "chunk": speech.CHATTERBOX_API_CHUNK,
        "exaggeration": 0.5,
        "cfg_scale": 0.5,
    })


def voice_key() -> str:
    """The hosted service key, for the player, and for nothing else.

    It stays inside the app: it is never logged, never spoken, never put in a
    message and never shown on a screen.
    """
    if _state["context"] is None:
        return json.dumps({"key": ""})
    return json.dumps({"key": str(_state["context"].config.get("chatterbox_api_key") or "")})


#: What the phone says about the hosted voice, on the page of things it cannot do.
PHONE_VOICE_LINES = (
    "The downloaded Chatterbox voice cannot run on a phone: it needs PyTorch and "
    "about 3.2 gigabytes of weights. The internet route works if you set a key.",
    "With Chatterbox over the internet chosen, the answer is sent to fal.ai to be "
    "spoken, and it is paid for by the character. The phone's own voice sends nothing.",
)


#: What the phone says about the place it used, one sentence per reason it may
#: not have one. Nothing is guessed silently: a place the app did not get is
#: named as a fallback, so it never answers confidently about the wrong town.
#: The reasons the phone may have no fix, plus "fix" for when it has one.
HERE_SOURCES = ("fix", "denied", "off", "timeout", "none")

HERE_SENTENCES = {
    "denied": "I cannot get your location, because the app is not allowed to, so I "
              "asked about the place your network suggests.",
    "off": "Your location is switched off on the phone, so I asked about the place "
           "your network suggests.",
    "timeout": "I could not get a location fix just now, so I asked about the place "
               "your network suggests.",
    "none": "I have no location from the phone yet, so I asked about the place your "
            "network suggests.",
}


def set_here(payload: str) -> str:
    """Remember the phone's own place, or why there is none.

    Kotlin works the location out, because only Android can ask for it and only
    Android can name the district. What arrives is either a fix with a name, or
    the reason there is no fix.
    """
    data = json.loads(payload or "{}")
    source = str(data.get("source") or "none").strip().lower()
    if source not in HERE_SOURCES:
        source = "none"
    place = {"source": source}
    try:
        place["lat"] = float(data.get("lat"))
        place["lon"] = float(data.get("lon"))
    except (TypeError, ValueError):
        place["lat"] = None
        place["lon"] = None
    place["label"] = str(data.get("label") or "").strip()
    _state["here"] = place
    return json.dumps({"ok": True, "source": place["source"], "label": place["label"]})


def _here_sentence(place: dict) -> str:
    """What to say about the place used, or empty when the fix speaks for itself."""
    if place.get("lat") is not None and place.get("lon") is not None:
        label = str(place.get("label") or "").strip()
        if label:
            return "Using your location: " + label + "."
        return "Using the place your phone reported."
    return HERE_SENTENCES.get(str(place.get("source") or "none"), HERE_SENTENCES["none"])


def _weather_with_place(line: str):
    """(the line to run, what to say about the place) for a weather sentence.

    The weather service answers by coordinates, so the phone's own fix is used
    instead of an empty place, which would make the service guess from the network
    address and name a town he is not in. A place he names himself is left alone,
    and a sentence whose place cannot be read is never quietly swapped for the
    phone's own: it says instead that it fell back.
    """
    if _state["context"] is None:
        return line, ""
    from assistant import nlu, registry as registry_module

    known = registry_module.registry
    try:
        exact = nlu.interpret(line, known)
        loose = None if exact is not None else nlu.resolve(line, known)
    except Exception:
        return line, ""
    mapping = exact or loose
    if mapping is None or mapping.command != "weather":
        return line, ""
    if list(mapping.args or []):
        # He named a place, and it was read: ask about that one.
        return line, ""
    if exact is None:
        # The words reached the weather but the place in them was not understood,
        # so the answer must not pretend it knows which place he meant.
        return line, ("I could not tell which place you meant, so I asked about the "
                      "place your network suggests.")
    place = _state["here"] or {}
    if place.get("lat") is None or place.get("lon") is None:
        return line, _here_sentence(place)
    return "weather " + str(place["lat"]) + "," + str(place["lon"]), _here_sentence(place)


def check_line(line: str) -> str:
    """Does this sentence reach a command, and which one?

    Used before a dictated line is run, so a transcript that reaches nothing is
    not run at all. The same chain the run itself uses: the phrases first, then
    the model, so a sentence in another language is checked the same way it would
    be run, and the model is asked once rather than twice.
    """
    if _state["context"] is None:
        return json.dumps({"maps": False, "command": "", "line": line})
    from assistant import nlu, registry as registry_module, understanding

    known = registry_module.registry
    text = str(line or "").strip()
    try:
        mapping = nlu.interpret(text, known) or nlu.resolve(text, known)
    except Exception:
        mapping = None
    if mapping is not None:
        return json.dumps({"maps": True, "command": mapping.command, "line": text})
    try:
        chosen = understanding.understand(text, _state["context"].config, known)
    except Exception:
        chosen = None
    if not chosen:
        return json.dumps({"maps": False, "command": "", "line": text})
    rebuilt = chosen[0] + ((" " + " ".join(chosen[1])) if chosen[1] else "")
    return json.dumps({"maps": True, "command": chosen[0], "line": rebuilt})


def limits() -> str:
    """What the phone cannot do, in the app's own words, for the About screen."""
    return json.dumps(list(NOT_ON_THE_PHONE) + list(PHONE_VOICE_LINES))


#: The phone's own answer for a model that runs here but that no provider serves.
#: Pointing the row at a different model would be a lie if it were hidden, so the
#: row names the model it really reaches and says it is not the same size. Checked
#: against OpenRouter's own list of 489 models on 25 Dec 2026.
#: local model -> (the OpenRouter id, the name a person would say)
PHONE_API_SUBSTITUTES = {
    "nemotron-3.5-bolt-e2b": ("nvidia/nemotron-3.5-lightning:free", "Nemotron 3.5 Lightning"),
    "nemotron-3.5-bolt-e4b": ("nvidia/nemotron-3.5-lightning:free", "Nemotron 3.5 Lightning"),
    "llama3.2:1b": ("meta-llama/llama-3.2-3b-instruct", "Llama 3.2 3B"),
    "llama3.2": ("meta-llama/llama-3.2-3b-instruct", "Llama 3.2 3B"),
    "gemma4:12b": ("google/gemma-4-26b-a4b-it:free", "Gemma 4 26B A4B"),
    "gemma-4-e2b": ("google/gemma-4-26b-a4b-it:free", "Gemma 4 26B A4B"),
    "gemma-4-e4b": ("google/gemma-4-26b-a4b-it:free", "Gemma 4 26B A4B"),
    "gemma2:2b": ("google/gemma-2-27b-it", "Gemma 2 27B"),
    "gemma2:9b": ("google/gemma-2-27b-it", "Gemma 2 27B"),
    "qwen2.5:0.5b": ("qwen/qwen-2.5-72b-instruct", "Qwen 2.5 72B"),
    "qwen2.5:3b": ("qwen/qwen-2.5-72b-instruct", "Qwen 2.5 72B"),
    "qwen2.5:7b": ("qwen/qwen-2.5-72b-instruct", "Qwen 2.5 72B"),
    "qwen2.5:14b": ("qwen/qwen-2.5-72b-instruct", "Qwen 2.5 72B"),
    "qwen2.5:32b": ("qwen/qwen-2.5-72b-instruct", "Qwen 2.5 72B"),
    "mistral:7b": ("mistralai/mistral-small-3.2-24b-instruct", "Mistral Small 3.2 24B"),
    "phi3.5:3.8b": ("microsoft/phi-4", "Phi 4"),
    "deepseek-r1:1.5b": ("deepseek/deepseek-r1-0528", "DeepSeek R1 0528"),
    "deepseek-r1:8b": ("deepseek/deepseek-r1-0528", "DeepSeek R1 0528"),
    "deepseek-r1:32b": ("deepseek/deepseek-r1-0528", "DeepSeek R1 0528"),
    "deepseek-v3": ("deepseek/deepseek-v3.2", "DeepSeek V3.2"),
}

#: Models no provider serves at all. The row says so in words rather than
#: offering a button that would fail, which is what he asked for.
PHONE_NO_API = {
    "openclaw": "OpenClaw is your own service, not a model a provider serves, so "
                "there is no API route for it.",
    "openclaw-hosted": "OpenClaw hosted is reached through your own address and key "
                       "in Settings, not through a provider.",
    "mixtral:8x7b": "No provider serves a Mixtral model today, so this row has no "
                    "API route.",
}


def _phone_routes(key: str, routes: list) -> Tuple[list, str]:
    """The routes for one model on the phone, and a sentence about its API route.

    A model with an API route of its own keeps it. A model without one gets the
    nearest model of the same family, named exactly as the provider names it, so
    the row cannot be mistaken for the copy that runs here.
    """
    has_api = any(route.get("route") == "api" for route in routes)
    if has_api:
        return routes, ""
    stand_in = PHONE_API_SUBSTITUTES.get(key)
    if stand_in:
        identifier, spoken = stand_in
        note = ("The API route is " + spoken + " (" + identifier + "), the nearest "
                "model of the same family a provider serves. It is not the same size "
                "as the copy that runs here.")
        return routes + [{"route": "api", "provider": "openrouter", "name": identifier}], note
    return routes, PHONE_NO_API.get(key, "")


def catalog() -> str:
    """Every model, every route, in the words the desktop uses for it.

    The model picker is built from this, so the phone shows the same truth as
    the `models` command instead of a list someone typed out a second time.
    """
    from assistant import ai
    from assistant import catalog as book

    models = []
    for key in list(book.REQUIREMENTS):
        routes = [{"route": route, "provider": provider, "name": name}
                  for route, provider, name in book.routes_for(key)]
        routes, api_note = _phone_routes(key, routes)
        models.append({
            "key": key,
            "weight": book.weight_of(key),
            "runs": book.how_it_runs(key),
            "requirement": book.requirement_line(key),
            "routes": routes,
            "routes_line": book.routes_line(key),
            "weights": book.weights_line(key),
            "api_note": api_note,
        })
    for provider, lines in book.DOCUMENTED.items():
        for name, description in lines:
            routes, api_note = _phone_routes(name, [
                {"route": route, "provider": served, "name": served_name}
                for route, served, served_name in book.routes_for(name)])
            models.append({
                "key": name,
                "weight": book.weight_of(name),
                "runs": book.how_it_runs(name),
                "requirement": description,
                "routes": routes,
                "routes_line": book.routes_line(name),
                "weights": book.weights_line(name),
                "documented_by": provider,
                "api_note": api_note,
            })
    providers = []
    for name in ai.PROVIDERS:
        page, cost, runs = book.KEY_PAGES.get(name, ("", "", ""))
        providers.append({
            "id": name,
            "description": ai.PROVIDERS[name],
            "key_page": page,
            "cost": cost,
            "runs": book.WHERE.get(name, ""),
            "where": runs,
        })
    voices = [{"engine": engine, "languages": languages, "state": state, "note": note}
              for engine, languages, state, note in book.VOICE_MODELS]
    return json.dumps({"models": models, "providers": providers, "voices": voices,
                       "not_on_the_phone": NOT_ON_THE_PHONE})


#: Said plainly, in the app, in the same words the desktop uses for the same
#: gap. A control that cannot work is worse than a sentence that says why.
NOT_ON_THE_PHONE = [
    "Reading the screen and pressing other apps' buttons needs Windows' own "
    "accessibility layer. Android does not let one app drive another that way, so "
    "the commands that do it (click, type, and the screen reader helpers) are not "
    "on the phone yet.",
    "The local speech engines (Piper, Kokoro, Coqui, MeloTTS, StyleTTS2, Parler, "
    "Bark) are Windows programs. On the phone the answer is read by Android's own "
    "voice instead, and every one of those engines still appears in the voice list "
    "marked as not available here.",
    "Downloading a model to run on the phone needs Ollama, which does not run on "
    "Android. Every model that can only be downloaded says so, and its API route "
    "is offered in its place.",
    "Opening a program by name (app, notepad, excel, calculator, browser) opens the "
    "phone's own app instead where Android has an equivalent, and says so where it "
    "does not.",
    "Power actions (shut down, restart, sleep) are Windows actions. The phone says "
    "they are not available rather than doing nothing.",
]
