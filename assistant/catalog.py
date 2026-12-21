"""What the models are for, in one list.

Two kinds of model matter here, and they do different jobs:

* a generation model, which is asked questions and writes answers. It runs
  somewhere else, at the provider the person chose.
* a speech model, which reads the answers out loud. It runs on this computer.

Where a provider can list its models, the list comes from the provider. Where
it cannot, the names below come from the provider's documentation and the list
says so, so nobody mistakes a documented name for a live one.
"""
from __future__ import annotations

from typing import List, Tuple

from . import ai, speech

#: provider -> the names its documentation gives, with one line about each.
DOCUMENTED: dict = {
    "github": [
        ("openai/gpt-4o-mini", "a small general model: everyday questions, quick and cheap"),
        ("openai/gpt-4o", "a larger general model, better at longer reasoning"),
        ("meta/Llama-3.2-11B-Vision-Instruct", "Meta's Llama, for chat and pictures"),
    ],
    "openrouter": [
        ("meta-llama/llama-3.1-70b-instruct", "Meta's Llama, a large open model for chat"),
        ("google/gemma-2-9b-it", "Google's Gemma, a smaller open model for chat"),
        ("anthropic/claude-3.5-sonnet", "a general model for long answers and writing"),
        ("openai/gpt-4o-mini", "a small general model, quick and cheap"),
    ],
    "gemini": [
        ("gemini-2.0-flash", "Google's fast general model"),
        ("gemini-1.5-pro", "Google's larger model, for longer questions"),
    ],
    "openai": [
        ("YOUR_MODEL", "whatever the gateway offers; ask whoever runs it"),
    ],
    "ollama": [
        ("llama3.2", "Meta's Llama, small enough for a laptop"),
        ("gemma3", "Google's Gemma, small enough for a laptop"),
    ],
}

#: engine name -> one line about what it is for.
SPEECH_LINES = {
    "windows-sapi": "the Windows voice through pywin32: fastest, reads answers out loud",
    "windows-powershell": "the voice built into Windows: no package needed",
    "pyttsx3": "the pyttsx3 package, if it is installed",
    "kokoro": "Kokoro, a neural voice that runs here from model files you point it at",
    "piper": "Piper, a neural voice that runs here from a program and a voice file",
    "espeak-ng": "the small voice that comes with most Linux systems",
    "espeak": "the older small Linux voice",
    "spd-say": "the speech-dispatcher voice on Linux desktops",
    "say": "the voice built into macOS",
}


def _from_provider(config, timeout: float) -> Tuple[str, List[str]]:
    """Ask the provider for its list. Returns (source, names)."""
    provider = ai.provider_of(config)
    if provider == "ollama":
        return "provider", ai.models(config, timeout)
    key = str(config.get("ai_key") or "").strip()
    data = ai._request(ai.base_url_of(config) + "/models", None, timeout, key)
    names: List[str] = []
    if isinstance(data, dict):
        for item in data.get("data") or data.get("models") or []:
            if isinstance(item, dict):
                name = item.get("id") or item.get("name") or item.get("model")
                if name:
                    names.append(str(name))
    return "provider", sorted(names)


#: name (or family) -> one line about computer work it is suited for.
COMPUTER_WORK = {
    "gpt-4o-mini": "good for quick questions and short tool calls, cheap enough for everyday use",
    "gpt-4o": "better at longer steps and multi-step tool use, slower and dearer",
    "llama-3.1-70b": "open weights, good at following instructions and calling tools; needs a provider to host it",
    "llama-3.2": "small enough to run on a laptop; fine for short answers, weaker at long steps",
    "gemma-2-9b": "small open model; short answers and simple tool calls, not long chains",
    "gemma3": "small enough to run on a laptop; short answers and simple steps",
    "gemini-2.0-flash": "fast, good for short tool calls and quick lookups",
    "gemini-1.5-pro": "longer context, better for reading a lot of text before answering",
    "claude-3.5-sonnet": "strong at writing and careful step-by-step work, slower",
    "YOUR_MODEL": "whatever the gateway offers; ask whoever runs it",
}


def work_line(name: str) -> str:
    """One line about what kind of computer work this model suits."""
    lowered = (name or "").lower()
    for key, line in COMPUTER_WORK.items():
        if key.lower() in lowered:
            return line
    return "a general chat model; this list has no note about computer work for it"


def generation_rows(config, timeout: float = ai.MODELS_TIMEOUT) -> Tuple[str, List[Tuple[str, str]]]:
    """(where the list came from, [(name, what it is for)]).

    The source is "provider" when the provider answered, and "documented" when
    the names come from the documentation instead.
    """
    provider = ai.provider_of(config)
    try:
        source, names = _from_provider(config, timeout)
    except ai.AIError:
        source, names = "documented", []
    if source == "provider" and names:
        known = dict(DOCUMENTED.get(provider, []))
        return "provider", [
            (name, known.get(name, "a model this provider offers") + " - " + work_line(name))
            for name in names
        ]
    return "documented", [
        (name, purpose + " - " + work_line(name))
        for name, purpose in DOCUMENTED.get(provider, [])
    ]


def speech_rows(rate: int = 0, volume: int = 100, voice: str = "",
                kokoro_model: str = "", kokoro_voices: str = "",
                piper_binary: str = "", piper_model: str = "") -> List[Tuple[str, bool, str, str]]:
    """(engine, ready, what it is for, why not) for every voice engine here."""
    rows = speech.describe_backends(rate, volume, voice, kokoro_model,
                                    kokoro_voices, piper_binary, piper_model)
    return [(name, bool(ready), SPEECH_LINES.get(name, "a voice engine"),
             "" if ready else reason) for name, ready, reason in rows]


#: What a model can be asked to do here, in plain words, and whether it acts.
CAPABILITIES = [
    ("answer a question", "writes an answer to what he asked; changes nothing", False),
    ("hold a conversation", "keeps the last turns in chat.json so it can follow on", False),
    ("call a read command", "reads the time, the battery, the disk or finds a file, and the answer says so", False),
    ("call an add command", "saves a note or starts a timer he asked for; adds only", False),
    ("open a program or folder", "opens one of the known programs, or a folder by name", True),
    ("write a skill file", "propose writes a candidate into the staging folder; it runs only after his yes", True),
    ("hand work to OpenClaw", "sends the words he typed to a separately installed OpenClaw gateway", True),
]


def capabilities() -> list:
    """One line per capability, saying plainly whether it acts on the machine."""
    lines = []
    for name, text, acts in CAPABILITIES:
        lines.append(name + ": " + text + (" It acts, so it needs his permission." if acts
                                           else " It only reads or adds, and the answer says what it did."))
    return lines


def report(config, timeout: float = ai.MODELS_TIMEOUT) -> str:
    """The whole thing as words on the screen."""
    provider = ai.provider_of(config)
    chosen = str(config.get("ai_model") or "").strip()
    source, rows = generation_rows(config, timeout)
    lines = ["Generation models, for questions and answers. Provider: " + provider + "."]
    if chosen:
        lines.append("  Chosen: " + chosen)
    for name, purpose in rows:
        lines.append("  " + name + " - " + purpose)
    if source == "documented":
        lines.append(
            "  These names come from the provider's documentation, not from the provider: "
            "it did not give a list just now (no key, no connection, or no such address)."
        )
    else:
        lines.append("  The provider gave this list.")
    lines.append("")
    lines.append("Speech models, for reading answers out loud. These run on this computer.")
    for name, ready, note, reason in speech_rows(
        rate=int(config.get("speech_rate") or 0),
        volume=int(config.get("speech_volume") or 100),
        voice=str(config.get("speech_voice") or ""),
        kokoro_model=str(config.get("kokoro_model") or ""),
        kokoro_voices=str(config.get("kokoro_voices") or ""),
        piper_binary=str(config.get("piper_binary") or ""),
        piper_model=str(config.get("piper_model") or ""),
    ):
        if ready:
            lines.append("  " + name + " - " + note + " Ready on this machine.")
        else:
            lines.append("  " + name + " - " + note + " Not ready: " + (reason or "not on this machine") + ".")
    lines.append("")
    lines.append("What the assistant can ask a model to do, one line each:")
    for line in capabilities():
        lines.append("  " + line)
    lines.append("")
    lines.append("Choose a generation model with: settings set ai_model <name>. "
                 "Choose a voice with menu, item 4, or: settings set speech_backend <name>.")
    return "\n".join(lines)
