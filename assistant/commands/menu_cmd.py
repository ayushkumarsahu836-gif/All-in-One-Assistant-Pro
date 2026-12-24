"""The settings screen: numbers, spoken prompts, keyboard only.

Nothing here needs a mouse or a working screen. Every choice is a number,
every question is spoken as well as printed, and an empty answer always
closes the screen without changing anything.
"""
from __future__ import annotations

from typing import List

from .. import ai, catalog, speech
from ..registry import registry
from ..result import fail, ok

CHOICES = 13


def voice_state(ctx) -> str:
    return "on" if ctx.speaker.enabled else "off"


def voice_name(ctx) -> str:
    chosen = str(ctx.config.get("speech_voice") or "")
    return chosen if chosen else "the default voice"


def engine_name(ctx) -> str:
    chosen = str(ctx.config.get("speech_backend") or "")
    running = ctx.speaker.backend.name
    if chosen:
        return chosen + " (chosen), running now: " + running
    return "automatic, running now: " + running


def provider_name(ctx) -> str:
    provider = ai.provider_of(ctx.config)
    return provider + ", key " + ai.mask(ctx.config.get("ai_key"))


def model_name(ctx) -> str:
    chosen = str(ctx.config.get("ai_model") or "").strip()
    return chosen if chosen else "none chosen yet"


def name_now(ctx) -> str:
    from .. import roles

    return roles.name_of(ctx.config)


def role_now(ctx) -> str:
    from .. import roles

    return roles.role_of(ctx.config) + ", " + roles.ROLES.get(roles.role_of(ctx.config), "")


def microphone_state(ctx) -> str:
    return "on" if ctx.config.get("microphone_enabled") else "off"


def fallback_name(ctx) -> str:
    provider = str(ctx.config.get("ai_fallback_provider") or "").strip()
    if not provider:
        return "nothing, say what happened"
    model = str(ctx.config.get("ai_fallback_model") or "").strip()
    return provider + (", model " + model if model else "")


def screen_text(ctx) -> str:
    """The whole screen, as words, in the order it is spoken."""
    return "\n".join(
        [
            "Settings. Type a number and press Enter.",
            "  1. Voice: " + voice_state(ctx),
            "  2. Voice to use: " + voice_name(ctx),
            "  3. Speaking speed: " + str(ctx.config.get("speech_rate")),
            "  4. Voice engine: " + engine_name(ctx),
            "  5. AI model: " + model_name(ctx),
            "  6. AI provider: " + provider_name(ctx),
            "  7. What it calls itself: " + name_now(ctx),
            "  8. What you mostly do here: " + role_now(ctx),
            "  9. Microphone: " + microphone_state(ctx),
            "  10. If a local model fails, use: " + fallback_name(ctx),
            "  11. Check for updates",
            "  12. Read out every setting",
            "  13. Close the settings screen",
        ]
    )


def _save(ctx, key: str, value) -> str:
    """Store one setting and say plainly what happened."""
    try:
        stored = ctx.config.set(key, value)
    except (KeyError, ValueError) as exc:
        return "That value could not be used: " + str(exc) + ". Nothing was changed."
    try:
        ctx.config.save()
    except OSError:
        return "Changed for this session only: the settings file could not be saved."
    return key + " is now " + str(stored) + "."


def _toggle_voice(ctx) -> str:
    if ctx.speaker.enabled:
        ctx.speaker.enabled = False
        message = _save(ctx, "speech_enabled", False)
        return "The voice is off. Answers are still printed as text. " + message
    if not ctx.speaker.backend.available:
        return "No voice was found on this machine, so there is nothing to turn on. Text output still works."
    ctx.speaker.enabled = True
    return "The voice is on. " + _save(ctx, "speech_enabled", True)


def _choose_voice(ctx) -> str:
    voices = speech.list_voices()
    if not voices:
        return (
            "This machine does not offer a choice of voice. On Windows the list comes from "
            "the installed voices; here the assistant uses whatever voice it found."
        )
    lines = ["Voices on this machine. Type the number you want, or 0 for the default."]
    for index, name in enumerate(voices, start=1):
        lines.append("  " + str(index) + ". " + name)
    ctx.emit("\n".join(lines))
    answer = ctx.ask("Voice number: ").strip()
    if not answer:
        return "Nothing was changed."
    if answer == "0":
        ctx.speaker.apply(voice="")
        return "Using the default voice. " + _save(ctx, "speech_voice", "")
    if not answer.isdigit() or not 1 <= int(answer) <= len(voices):
        return "That is not one of the numbers on the screen. Nothing was changed."
    chosen = voices[int(answer) - 1]
    changed = ctx.speaker.apply(voice=chosen)
    message = _save(ctx, "speech_voice", chosen)
    if not changed:
        message += " It takes effect when you start the assistant again."
    return message


def _choose_rate(ctx) -> str:
    ctx.emit("Speaking speed. Type a number from minus 10, the slowest, to 10, the fastest. Zero is normal.")
    answer = ctx.ask("Speed: ").strip().lower()
    if not answer:
        return "Nothing was changed."
    if answer in {"slower", "slow"}:
        answer = str(max(-10, int(ctx.config.get("speech_rate")) - 1))
    if answer in {"faster", "fast"}:
        answer = str(min(10, int(ctx.config.get("speech_rate")) + 1))
    if answer in {"normal", "default"}:
        answer = "0"
    try:
        number = int(answer)
    except ValueError:
        return "That is not a number. Nothing was changed."
    if not -10 <= number <= 10:
        return "The speed has to be between minus 10 and 10. Nothing was changed."
    changed = ctx.speaker.apply(rate=number)
    message = _save(ctx, "speech_rate", number)
    if not changed:
        message += " It takes effect when you start the assistant again."
    return message


def _choose_engine(ctx) -> str:
    rows = speech.describe_backends(
        rate=int(ctx.config.get("speech_rate")),
        volume=int(ctx.config.get("speech_volume")),
        voice=str(ctx.config.get("speech_voice") or ""),
        kokoro_model=str(ctx.config.get("kokoro_model") or ""),
        kokoro_voices=str(ctx.config.get("kokoro_voices") or ""),
        piper_binary=str(ctx.config.get("piper_binary") or ""),
        piper_model=str(ctx.config.get("piper_model") or ""),
        coqui_model=str(ctx.config.get("coqui_model") or ""),
        f5tts_model=str(ctx.config.get("f5tts_model") or ""),
        chatterbox_model=str(ctx.config.get("chatterbox_model") or ""),
        chatterbox_language=str(ctx.config.get("chatterbox_language") or "en"),
        chatterbox_t3=str(ctx.config.get("chatterbox_t3") or "v3"),
        chatterbox_api_key=str(ctx.config.get("chatterbox_api_key") or ""),
    )
    lines = ["Voice engines. Type the number you want, or 0 for automatic."]
    for index, (name, available, reason) in enumerate(rows, start=1):
        state = "ready" if available else "not available: " + reason
        lines.append("  " + str(index) + ". " + name + ", " + state)
    ctx.emit("\n".join(lines))
    answer = ctx.ask("Engine number: ").strip()
    if not answer:
        return "Nothing was changed."
    if answer == "0":
        return "Using automatic choice. " + _save(ctx, "speech_backend", "")
    if not answer.isdigit() or not 1 <= int(answer) <= len(rows):
        return "That is not one of the numbers on the screen. Nothing was changed."
    name, available, reason = rows[int(answer) - 1]
    message = _save(ctx, "speech_backend", name)
    if available:
        message += " It takes effect when you start the assistant again."
    else:
        message += " That engine is not ready (" + reason + "), so the automatic choice will be used until it is."
    return message


def _choose_model(ctx) -> str:
    provider = ai.provider_of(ctx.config)
    if provider != "ollama":
        ctx.emit(
            "The provider is "
            + provider
            + ", which keeps its own list of models. Type the model name it offers, "
            "for example openai/gpt-4o-mini, or press Enter to leave it as it is."
        )
        answer = ctx.ask("Model: ").strip()
        if not answer:
            return "Nothing was changed."
        return _save(ctx, "ai_model", answer) + " " + catalog.routes_line(answer)
    try:
        available = ai.models(ctx.config)
    except ai.AIError as exc:
        return "No model list could be read: " + str(exc) + ". " + ai.setup_hint(ctx.config) + " Nothing was changed."
    if not available:
        return "The local server has no model downloaded. " + ai.setup_hint(ctx.config) + " Nothing was changed."
    lines = ["Models on this computer. Type the number you want."]
    for index, name in enumerate(available, start=1):
        lines.append("  " + str(index) + ". " + name)
    ctx.emit("\n".join(lines))
    answer = ctx.ask("Model number: ").strip()
    if not answer:
        return "Nothing was changed."
    if not answer.isdigit() or not 1 <= int(answer) <= len(available):
        return "That is not one of the numbers on the screen. Nothing was changed."
    chosen = available[int(answer) - 1]
    return "Chosen. " + _save(ctx, "ai_model", chosen) + " " + catalog.routes_line(chosen)


def _choose_provider(ctx) -> str:
    names = list(ai.PROVIDERS)
    lines = ["Where the model runs. Type the number you want."]
    for index, name in enumerate(names, start=1):
        lines.append("  " + str(index) + ". " + name + ": " + ai.PROVIDERS[name])
    lines.append("The key is kept in the settings file and shown only masked.")
    lines.append("Model names: Llama (meta-llama/llama-3.1-70b-instruct at OpenRouter), "
                 "Gemma (google/gemma-4-31b-it:free), Gemini (gemini-flash-latest), "
                 "Claude (claude-sonnet-4-5 at Anthropic).")
    lines.append("For the page where that provider's key is made, type apikey.")
    ctx.emit("\n".join(lines))
    answer = ctx.ask("Provider number: ").strip()
    if not answer:
        return "Nothing was changed."
    if not answer.isdigit() or not 1 <= int(answer) <= len(names):
        return "That is not one of the numbers on the screen. Nothing was changed."
    chosen = names[int(answer) - 1]
    said = "Chosen. " + _save(ctx, "ai_provider", chosen)
    if chosen == "ollama":
        return said + " " + ai.SETUP["ollama"]
    ctx.emit(
        "A key is needed for " + chosen + ". Type it and press Enter, or press Enter alone to keep the one already set. "
        "It will be visible on the screen while you type it."
    )
    key = ctx.ask("Key: ").strip()
    if key:
        said += " " + _save(ctx, "ai_key", key)
    return said


def _choose_name(ctx) -> str:
    """Ask for the name in words, keeping the current one on an empty answer."""
    from .. import roles

    current = roles.name_of(ctx.config)
    ctx.emit("What should the assistant call itself? It is used in the prompt, in what it "
             "says when it starts, and in the window title.")
    answer = ctx.ask("Name, or Enter to keep " + current + ": ").strip()
    if not answer:
        return "The name is still " + current + ". Nothing was changed."
    message = _save(ctx, "assistant_name", answer)
    try:
        from ..cli import set_window_title

        set_window_title(ctx.config)
    except Exception:
        pass
    return "It will call itself " + answer + " from now on. " + message


def _choose_role(ctx) -> str:
    """Ask the one role question again, with the same numbers as the first run."""
    from .. import roles

    ctx.emit(roles.role_question())
    answer = ctx.ask("Number: ").strip()
    if not answer:
        return "The role is still " + roles.role_of(ctx.config) + ". Nothing was changed."
    chosen = roles.role_from_number(answer)
    if not chosen:
        return "That is not one of the numbers, so the role is still " + roles.role_of(ctx.config) + "."
    message = _save(ctx, "role", chosen)
    return "Set up for " + chosen + ": " + roles.ROLES[chosen] + ". " + message


def _toggle_microphone(ctx) -> str:
    """The microphone switch the user controls himself."""
    from .. import hearing

    if ctx.config.get("microphone_enabled"):
        message = _save(ctx, "microphone_enabled", False)
        return ("The microphone is off. It will not open, even when the window opens, "
                "until you switch it back on. " + message)
    if not hearing.can_listen(ctx.config):
        return ("Speech recognition is not available on this machine, so the microphone cannot "
                "be used yet, and nothing was changed. Installing the speech package makes it "
                "possible, and this switch then turns it on.")
    message = _save(ctx, "microphone_enabled", True)
    return "The microphone is on. " + message


def _choose_fallback(ctx) -> str:
    """Where the question goes when a model installed here will not run."""
    names = list(ai.PROVIDERS)
    lines = ["If a model installed on this computer will not run, where should the question go instead?"]
    lines.append("  0. Nowhere: say plainly what happened and stop.")
    for index, name in enumerate(names, start=1):
        lines.append("  " + str(index) + ". " + name + ": " + ai.PROVIDERS[name])
    ctx.emit("\n".join(lines))
    answer = ctx.ask("Number: ").strip()
    if not answer:
        return "Nothing was changed."
    if not answer.isdigit() or not 0 <= int(answer) <= len(names):
        return "That is not one of the numbers on the screen. Nothing was changed."
    if answer == "0":
        said = _save(ctx, "ai_fallback_provider", "")
        said += " " + _save(ctx, "ai_fallback_model", "")
        return said + " A model that will not run is reported, not replaced."
    chosen = names[int(answer) - 1]
    said = "Chosen. " + _save(ctx, "ai_fallback_provider", chosen)
    ctx.emit("Which model should answer there? Type the name, or press Enter alone to leave it empty and use that provider's default.")
    model = ctx.ask("Model: ").strip()
    if model:
        said += " " + _save(ctx, "ai_fallback_model", model)
    return said


def _check_for_updates(ctx) -> str:
    """Check for a newer version, and say plainly what was found."""
    from .core import cmd_update

    result = cmd_update(ctx, [])
    if result.text:
        ctx.emit(result.text)
    if result.spoken:
        ctx.speaker.say(result.spoken)
    return "That was the update check."


def _read_everything(ctx) -> str:
    from .core import SETTING_HELP

    lines = ["Every setting, and where it is kept."]
    for key in ctx.config.keys():
        lines.append("  " + key + " = " + str(ctx.config.get(key)))
        help_text = SETTING_HELP.get(key, "")
        if help_text:
            lines.append("      " + help_text)
    chosen_model = str(ctx.config.get("ai_model") or "").strip()
    if chosen_model:
        lines.append("")
        lines.append("Routes for the chosen model, " + chosen_model + ":")
        lines.append("  " + catalog.routes_line(chosen_model))
    lines.append("Settings file: " + str(ctx.config.path))
    return "\n".join(lines)


@registry.command(
    "menu",
    "Opens the settings screen: numbered choices, spoken prompts, keyboard only.",
    "menu",
    category="settings",
    aliases=("configure",),
    example="menu",
)
def cmd_menu(ctx, args):
    """One number at a time until the screen is closed."""
    changes: List[str] = []
    while True:
        ctx.emit(screen_text(ctx))
        answer = ctx.ask("Number: ").strip().lower()
        if answer in {"", "13", "close", "exit", "quit", "band"}:
            break
        made_a_change = answer in {"1", "2", "3", "4", "5", "6", "7", "8", "9", "10"}
        if answer == "1":
            said = _toggle_voice(ctx)
        elif answer == "2":
            said = _choose_voice(ctx)
        elif answer == "3":
            said = _choose_rate(ctx)
        elif answer == "4":
            said = _choose_engine(ctx)
        elif answer == "5":
            said = _choose_model(ctx)
        elif answer == "6":
            said = _choose_provider(ctx)
        elif answer == "7":
            said = _choose_name(ctx)
        elif answer == "8":
            said = _choose_role(ctx)
        elif answer == "9":
            said = _toggle_microphone(ctx)
        elif answer == "10":
            said = _choose_fallback(ctx)
        elif answer == "11":
            said = _check_for_updates(ctx)
        elif answer == "12":
            said = _read_everything(ctx)
        else:
            said = "Please type a number from 1 to " + str(CHOICES) + "."
        ctx.emit(said)
        if made_a_change and "Nothing was changed" not in said:
            changes.append(said)
    closing = "The settings screen is closed."
    if changes:
        closing += " " + str(len(changes)) + " change" + ("" if len(changes) == 1 else "s") + " made in this visit."
    else:
        closing += " Nothing was changed."
    return ok(closing)


@registry.command(
    "apikey",
    "Opens the page where the chosen provider makes API keys, and says how to set one.",
    "apikey",
    category="settings",
    aliases=("keypage", "getkey"),
)
def cmd_apikey(ctx, args):
    """The page belongs to the provider; nothing is filled in or created for him."""
    from .. import winutil

    provider = ai.provider_of(ctx.config)
    label, address = ai.api_page(provider)
    if provider == "ollama":
        ctx.emit(label + ": " + address + "\nOllama needs no key at all.")
        return ok("Ollama needs no key. " + address)
    worked, said = winutil.open_target(address)
    lines = [
        label + " for " + provider + ":",
        "  " + address,
        said + ("." if not said.endswith(".") else ""),
        "Make or copy the key there yourself, then set it here with: settings set ai_key YOUR_KEY",
        "The key is kept in the settings file and shown only masked, as " + ai.mask(ctx.config.get("ai_key")),
    ]
    ctx.emit("\n".join(lines))
    return ok(label + " for " + provider + ": " + address + ". " + said)


@registry.command(
    "voices",
    "Lists the voices this machine offers, and which voice engines are ready.",
    "voices",
    category="settings",
    aliases=("voicelist",),
)
def cmd_voices(ctx, args):
    names = speech.list_voices()
    rows = speech.describe_backends(
        rate=int(ctx.config.get("speech_rate")),
        volume=int(ctx.config.get("speech_volume")),
        voice=str(ctx.config.get("speech_voice") or ""),
        kokoro_model=str(ctx.config.get("kokoro_model") or ""),
        kokoro_voices=str(ctx.config.get("kokoro_voices") or ""),
        piper_binary=str(ctx.config.get("piper_binary") or ""),
        piper_model=str(ctx.config.get("piper_model") or ""),
        coqui_model=str(ctx.config.get("coqui_model") or ""),
        f5tts_model=str(ctx.config.get("f5tts_model") or ""),
        chatterbox_model=str(ctx.config.get("chatterbox_model") or ""),
        chatterbox_language=str(ctx.config.get("chatterbox_language") or "en"),
        chatterbox_t3=str(ctx.config.get("chatterbox_t3") or "v3"),
        chatterbox_api_key=str(ctx.config.get("chatterbox_api_key") or ""),
    )
    lines = ["Voice engines on this machine:"]
    for name, available, reason in rows:
        lines.append("  " + name + ": " + ("ready" if available else "not available, " + reason))
    lines.append("")
    if names:
        lines.append("Voices offered by Windows:")
        for name in names:
            lines.append("  " + name)
    else:
        lines.append("This machine does not report a list of voice names.")
    lines.append("Choose an engine with menu, then 4. Choose a voice with menu, then 2.")
    return ok("\n".join(lines), speak="The voice engines are on the screen.")
