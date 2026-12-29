"""Asking a model that lives somewhere else, and choosing which one."""
from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

from .. import proc
from .. import ai, catalog, modeltools, roles
from ..registry import registry
from ..result import fail, ok


#: The words that pick a route on purpose, so both routes are offered, not one.
ROUTE_WORDS = {"download": "download", "local": "download", "ollama": "download",
               "api": "api", "remote": "api", "online": "api"}


def _missing(ctx, reason: str = "") -> str:
    message = "No AI model is set up yet, so there is no answer to give."
    if reason:
        message += " The reason: " + reason + "."
    return (message + "\n\n" + catalog.model_choices()
            + "\n\n" + ai.setup_hint(ctx.config) + " Nothing was sent anywhere.")


def _timeout(ctx) -> float:
    try:
        return float(ctx.config.get("ai_timeout"))
    except (TypeError, ValueError):
        return float(ai.DEFAULT_TIMEOUT)


def _chat_store(ctx) -> ai.ChatStore:
    return ai.ChatStore(Path(ctx.config.path).parent / "chat.json")


def _through_a_provider(ctx, question: str):
    """Try the same question through a provider, when a local model will not run.

    Returns (answer, note) or (None, why). The settings are put back exactly as
    they were, so a fallback never quietly changes what the person chose.
    """
    saved_provider = ai.provider_of(ctx.config)
    saved_model = str(ctx.config.get("ai_model") or "")
    has_key = bool(str(ctx.config.get("ai_key") or "").strip())
    # The same model over the API comes first: it is the model he chose, not a
    # neighbour of it, so a local model that will not run is not a dead end.
    # This is checked before the fallback provider, because a route to the same
    # model needs no setting at all.
    same_provider, same_model = catalog.api_route_for(saved_model)
    same = False
    if same_provider and has_key:
        fallback, model, same = same_provider, same_model, True
    else:
        fallback = str(ctx.config.get("ai_fallback_provider") or "").strip()
        if not fallback or fallback == "ollama":
            if same_provider:
                return None, ("The same model is served over the API as " + same_provider
                              + "'s " + same_model + ", but there is no key for it yet: type "
                              "apikey for its page, and a question will go there instead.")
            return None, "no fallback provider is set"
        if not has_key:
            return None, "there is no key for " + fallback
        model = str(ctx.config.get("ai_fallback_model") or "").strip() or ai.EXAMPLES.get(fallback, "")
        if not model:
            return None, "no model is named for " + fallback
    try:
        ctx.config.set("ai_provider", fallback)
        ctx.config.set("ai_model", model)
        answer = ai.ask(question, ctx.config, _timeout(ctx))
    except ai.AIError as exc:
        return None, "the provider " + fallback + " could not answer either: " + str(exc)
    finally:
        try:
            ctx.config.set("ai_provider", saved_provider)
            ctx.config.set("ai_model", saved_model)
        except Exception:
            pass
    if same:
        return answer, ("Answered through " + fallback + " (" + model + "): the same model, "
                        "over the API, because it will not run on this computer.")
    return answer, ("Answered through " + fallback + " (" + model + "): the local model did "
                    "not run, so the question went to the provider chosen under \"If a local "
                    "model fails\".")


@registry.command(
    "ask",
    "Asks the model you chose, and speaks the answer.",
    "ask <question>",
    category="ai",
    aliases=("question", "poocho"),
    example="ask what is a good way to practise typing",
    slow=True,
)
def cmd_ask(ctx, args):
    question = " ".join(args).strip()
    if not question:
        return fail("What should I ask? For example: ask what is a good way to practise typing")
    if not str(ctx.config.get("ai_model") or "").strip():
        return fail(_missing(ctx, "no model is chosen"))
    allowed = bool(ctx.config.get("allow_model_commands", True)) and ai.provider_of(ctx.config) != "ollama"
    try:
        if allowed:
            from ..cli import dispatch

            runner = modeltools.runner_for(dispatch, ctx)
            answer, actions = ai.ask_with_tools(question, ctx.config, runner, _timeout(ctx))
        else:
            answer, actions = ai.ask(question, ctx.config, _timeout(ctx)), []
    except ai.AIError as exc:
        why = ""
        if ai.provider_of(ctx.config) == "ollama":
            answer, why = _through_a_provider(ctx, question)
            if answer:
                return ok(why + "\n\n" + answer)
        local = _without_the_model(ctx, question)
        head = ("The model could not answer: " + str(exc) + ". "
                + (why + " " if why else "")
                + ai.setup_hint(ctx.config) + " Nothing was invented.")
        if local:
            return ok(head + "\n\nWhat I could do without it:\n" + local
                      + "\n\nType the same question again to retry the model.")
        return fail(head + " Type the same question again to retry, or type help for what works "
                     "with no model at all.")
    model = str(ctx.config.get("ai_model") or "").strip()
    provider = ai.provider_of(ctx.config)
    which = "Answered by " + (model or "the provider's default model") + " at " + provider + "."
    if actions:
        done = ["It ran " + name + ": " + words for name, words, _worked in actions]
        return ok(which + "\n" + "\n".join(done) + "\n\n" + answer)
    return ok(which + "\n\n" + answer)


#: Commands that need no model, so they still work when it cannot be reached.
LOCAL_FALLBACK = ("time", "today", "battery", "disk", "ip", "network", "processes",
                  "note", "todo", "timers", "count", "calc", "version", "voices")


def _without_the_model(ctx, question: str) -> str:
    """Try the question as a local command, so a dead model is not a dead end."""
    from ..cli import dispatch, resolve
    from ..registry import parse_line

    try:
        name, args, raw = parse_line(question)
        if not name:
            return ""
        name, args = resolve(name, args, raw, ctx)
    except Exception:
        return ""
    if name not in LOCAL_FALLBACK:
        return ""
    try:
        result = dispatch(name, list(args), ctx)
    except Exception:
        return ""
    return result.text or ""


@registry.command(
    "code",
    "Asks the model for code, shows it, and offers to save it to a file. It is never run.",
    "code <what the code should do>",
    category="ai",
    aliases=("writecode", "generate"),
    example="code a Python function that reverses a string",
)
def cmd_code(ctx, args):
    request = " ".join(args).strip()
    if not request:
        return fail("What should the code do? For example: code a Python function that reverses a string")
    if not str(ctx.config.get("ai_model") or "").strip():
        return fail(_missing(ctx, "no model is chosen"))
    prompt = (
        roles.role_prompt(ctx.config) + " "
        "Write the code for this request, and nothing else. Put the code in one fenced block, "
        "say which language on the first line of the block, and add one short sentence about what "
        "it does before the block. The person cannot see the screen, so keep the code plain and "
        "the explanation short. Request: " + request
    )
    try:
        answer = ai.ask(prompt, ctx.config, _timeout(ctx))
    except ai.AIError as exc:
        return fail("The model could not answer: " + str(exc) + ". " + ai.setup_hint(ctx.config)
                    + " Nothing was written to a file.")
    ctx.emit(answer)

    # Which format: his choice, not an assumption.
    suffix = _ask_suffix(ctx)
    if suffix is None:
        return ok("Nothing was saved. The code is above, and nothing was run.")

    # An explanation, from the model, at the depth he asks for.
    said = []
    level = ctx.ask("Would you like it explained? Type basic, or detailed, or press Enter for no: ").strip().lower()
    if level in {"basic", "simple", "b", "detailed", "detail", "full", "d"}:
        depth = "in a few short sentences, in plain words" if level.startswith(("b", "s")) else (
            "step by step, in plain words, covering each part and any assumption it makes")
        ask_for = ("Explain this code " + depth + ". The person using this cannot see the screen, so "
                   "describe what it does rather than how it looks, and do not repeat the code itself. "
                   "Code:\n" + answer)
        try:
            explanation = ai.ask(ask_for, ctx.config, _timeout(ctx))
        except ai.AIError as exc:
            said.append("The explanation could not be fetched: " + str(exc))
        else:
            ctx.emit("Explanation from the model:\n" + explanation)
            said.append("The explanation above came from the model.")

    path = ctx.ask("Save it to a file? Type a full path and press Enter, or press Enter alone to keep it on screen only: ").strip()
    if not path:
        said.append("Not saved. The code is above, and nothing was run.")
        return ok("\n".join(said))
    target = Path(os.path.expanduser(path))
    if not target.suffix:
        target = target.with_suffix(suffix)
    if target.exists() and not ctx.confirm(str(target) + " already exists. Replace it?"):
        said.append("Not saved. The file was left alone.")
        return ok("\n".join(said))
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(answer + "\n", encoding="utf-8")
    except OSError as exc:
        return fail("That file could not be written: " + str(exc))
    said.append("Saved to " + str(target) + ". It was not run, and nothing in it was executed.")

    # VS Code, if it is here: open the file, or say plainly that it is not installed.
    editor = shutil.which("code") or shutil.which("code.cmd")
    if editor:
        if ctx.confirm("Open it in Visual Studio Code now?"):
            try:
                proc.run([editor, str(target)], capture_output=True, timeout=60)
            except (OSError, subprocess.SubprocessError) as exc:
                said.append("VS Code could not be started: " + str(exc))
            else:
                said.append("Opened in VS Code.")
    else:
        said.append("Visual Studio Code is not installed on this machine: there is no code "
                    "command on the path, so the file was not opened. Install it from "
                    "https://code.visualstudio.com if you want that.")

    # A VS Code snippet, as text he can save. Never written into a project for him.
    kind = ctx.ask("Would you like a VS Code snippet as well? Type launch for a launch.json, "
                   "settings for a settings snippet, or press Enter for no: ").strip().lower()
    if kind in {"launch", "settings", "l", "s"}:
        wanted = ("a .vscode/launch.json that runs this file with the right program"
                  if kind.startswith("l") else "a VS Code settings.json snippet that suits this file")
        snippet_prompt = (
            "Write " + wanted + " for the code below, as one JSON block and nothing else. "
            "Do not include anything that would run automatically. Code:\n" + answer
        )
        try:
            snippet = ai.ask(snippet_prompt, ctx.config, _timeout(ctx))
        except ai.AIError as exc:
            said.append("The snippet could not be fetched: " + str(exc))
        else:
            ctx.emit("VS Code snippet from the model:\n" + snippet)
            said.append("The snippet above came from the model and was not written anywhere.")
            where = ctx.ask("Save the snippet to a file? Type a path such as .vscode/launch.json, "
                            "or press Enter to leave it on screen: ").strip()
            if where:
                snippet_path = Path(os.path.expanduser(where))
                if not snippet_path.suffix:
                    snippet_path = snippet_path.with_suffix(".json")
                if snippet_path.exists() and not ctx.confirm(str(snippet_path) + " already exists. Replace it?"):
                    said.append("The snippet was not saved; that file was left alone.")
                else:
                    try:
                        snippet_path.parent.mkdir(parents=True, exist_ok=True)
                        snippet_path.write_text(snippet + "\n", encoding="utf-8")
                    except OSError as exc:
                        said.append("The snippet could not be saved: " + str(exc))
                    else:
                        said.append("The snippet was saved to " + str(snippet_path)
                                    + ". Nothing was added to a project for you.")
    return ok("\n".join(said))


#: The formats he is most likely to want, and the extension each one means.
FORMATS = {
    "py": ".py", "python": ".py",
    "js": ".js", "javascript": ".js",
    "ts": ".ts", "typescript": ".ts",
    "html": ".html",
    "css": ".css",
    "json": ".json",
    "sh": ".sh", "bash": ".sh",
    "ps1": ".ps1", "powershell": ".ps1",
    "bat": ".bat", "cmd": ".bat",
    "java": ".java",
    "c": ".c",
    "cs": ".cs",
    "go": ".go",
    "rs": ".rs", "rust": ".rs",
    "sql": ".sql",
    "md": ".md", "markdown": ".md",
    "txt": ".txt", "text": ".txt",
}


def _ask_suffix(ctx):
    """Ask which format he wants. None means he changed his mind."""
    answer = ctx.ask(
        "Which file format? Type one of py, js, html, css, json, sh, ps1, java, c, cs, go, rs, sql, md, txt, "
        "or press Enter for txt: "
    ).strip().lower().lstrip(".")
    if answer in {"no", "cancel", "stop"}:
        return None
    if not answer:
        return ".txt"
    if answer in FORMATS:
        return FORMATS[answer]
    if answer.startswith(".") and 1 < len(answer) <= 6:
        return answer
    ctx.emit("That is not one of the formats listed, so txt is used.")
    return ".txt"


@registry.command(
    "chat",
    "Talks with the model, remembering the conversation: chat how do I ...",
    "chat <message> | chat clear",
    category="ai",
    aliases=("talk", "baat"),
    example="chat how do I practise typing",
    slow=True,
)
def cmd_chat(ctx, args):
    store = _chat_store(ctx)
    if args and args[0].lower() in {"clear", "forget", "new", "reset"}:
        store.clear()
        return ok("The conversation is cleared. The next chat starts fresh.")

    message = " ".join(args).strip()
    if not message:
        kept = store.load()
        if not kept:
            return fail("There is no conversation yet. Start one with: chat how do I practise typing")
        asked = len([item for item in kept if item["role"] == "user"])
        return ok(
            "This conversation has "
            + str(asked)
            + " question"
            + ("" if asked == 1 else "s")
            + " so far. Continue with: chat your next question, or clear it with: chat clear"
        )

    if not str(ctx.config.get("ai_model") or "").strip():
        return fail(_missing(ctx, "no model is chosen"))

    history = store.load()
    history.append({"role": "user", "content": message})
    # The model is told what it is called before the conversation starts, so it
    # answers to the name he set instead of inventing one of its own. It goes
    # with the question and is not kept in the conversation itself.
    who = ai.persona(ctx.config)
    sending = ([{"role": "system", "content": who}] if who else []) + history
    try:
        answer = ai.chat(sending, ctx.config, _timeout(ctx))
    except ai.AIError as exc:
        return fail("The model could not answer: " + str(exc) + ". " + ai.setup_hint(ctx.config) + " Nothing was invented.")
    history.append({"role": "assistant", "content": answer})
    try:
        store.save(history)
    except OSError:
        pass
    return ok(answer)


@registry.command(
    "aimodel",
    "Shows which provider and model the assistant would use, and whether the key is set.",
    "aimodel",
    category="ai",
    aliases=("aistatus", "provider"),
)
def cmd_aimodel(ctx, args):
    provider = ai.provider_of(ctx.config)
    model = str(ctx.config.get("ai_model") or "").strip() or "none chosen yet"
    lines = [
        "AI provider: " + provider + ", " + ai.PROVIDERS.get(provider, ""),
        "Address: " + ai.base_url_of(ctx.config),
        "Model: " + model,
        "Key: " + ai.mask(ctx.config.get("ai_key")),
        "Wait before giving up: " + str(ctx.config.get("ai_timeout")) + " seconds",
    ]
    if provider == "ollama":
        try:
            local = ai.models(ctx.config)
            lines.append("Models on this computer: " + (", ".join(local) if local else "none"))
        except ai.AIError as exc:
            lines.append("Models on this computer: could not be listed (" + str(exc) + ")")
    lines.append("")
    lines.append("To change any of it: menu, items 5 and 6. " + ai.setup_hint(ctx.config))
    return ok("\n".join(lines), speak="The AI settings are on the screen.")


@registry.command(
    "keys",
    "Lists, for each provider, the page a key comes from, what it costs, and whether the model runs remotely or here.",
    "keys",
    category="ai",
    aliases=("keypages", "wherekeys"),
)
def cmd_keys(ctx, args):
    return ok(catalog.keys_report(), speak="The key pages are on the screen.")


@registry.command(
    "model",
    "Says which provider and model would answer, and whether that name was confirmed live or only read in the docs.",
    "model",
    category="ai",
    aliases=("whichmodel", "currentmodel"),
)
def cmd_model(ctx, args):
    provider = ai.provider_of(ctx.config)
    chosen = str(ctx.config.get("ai_model") or "").strip()
    if not chosen:
        return ok(
            "No model is chosen yet, so nothing would answer. Provider: " + provider + ". "
            "Set one up with: setup, or choose one with: settings set ai_model <name>. "
            "Type models to see the names."
        )
    source, rows = catalog.generation_rows(ctx.config)
    names = [name for name, _purpose in rows]
    if source == "provider" and chosen in names:
        state = "live: the provider listed it just now."
    elif source == "provider":
        state = "not in the provider's list just now, so it is unconfirmed."
    else:
        state = "documented: the provider did not answer, so this name comes from the docs, not from a live check."
    return ok("Provider: " + provider + "\nModel: " + chosen + "\nState: " + state,
              speak="The model is " + chosen + " at " + provider + ". " + state)


@registry.command(
    "models",
    "Lists what each model is for: the generation models from the provider, and the speech models on this machine.",
    "models",
    category="ai",
    aliases=("aimodels", "llms"),
    slow=True,
)
def cmd_models(ctx, args):
    text = catalog.report(ctx.config)
    return ok(text, speak="The model list is on the screen.")


OLLAMA_STEPS = """Ollama runs a model on this computer, offline, with no key at all.

1. Open https://ollama.com/download in your browser and download the installer for
   Windows. Run it, and press Next through the wizard; there is nothing to choose.
2. When it finishes, Ollama is running in the background. To check, open a
   terminal and type: ollama --version
3. Download a model you have room for. In the terminal:
     ollama pull gemma4:12b        (about 8 GB of disk, needs a machine with the memory for it)
     ollama pull nvidia/NVIDIA-Nemotron-3.5-Bolt-E2B-2GB   (the small one, about 2 GB)
4. In the assistant:
     settings set ai_provider ollama
     settings set ai_model gemma4:12b
5. Check it: type models to see what is on this machine, then ask hello. If it
   answers with the network unplugged, it is truly local.
6. To go back to a remote provider: settings set ai_provider github

You may not need Ollama at all: every other provider runs over the internet and
works on a small laptop. Ollama is for when you want nothing to leave the
machine."""


def _where_to_run(ctx) -> str:
    """Ask where the model should run, and never leave the person at a dead end.

    Returns "local", "remote", or "" when nothing was chosen.
    """
    memory = catalog.machine_memory_gb()
    lines = ["Where should the model that answers questions run?", ""]
    if memory:
        lines.append("This computer has about " + str(memory) + " GB of memory.")
    lines.append("  1. A small model on this computer: no key, works offline.")
    for _key, label, command in catalog.SMALL_LOCAL:
        lines.append("       " + label + " - " + catalog.requirement_line(_key)
                     + " Fetch it with: " + command)
    lines.append("  2. A provider over the internet: needs a key, and nothing is downloaded.")
    lines.append("")
    lines.append(catalog.remote_route())
    lines.append("")
    lines.append("Everything a local model can do here also works through a provider, so a small "
                 "computer is never a dead end. Press Enter to skip this for now.")
    ctx.emit("\n".join(lines))
    ctx.speaker.say("Where should the model run? One for a small model on this computer, two for "
                    "a provider over the internet.")
    answer = ctx.ask("Number: ").strip().lower()
    if answer in {"1", "local", "here"}:
        return "local"
    if answer in {"2", "remote", "internet"}:
        return "remote"
    return ""


def _choose_small_local(ctx) -> str:
    """Offer the small models, smallest first, and save the choice."""
    lines = ["Which small model?"]
    for index, (_key, label, _command) in enumerate(catalog.SMALL_LOCAL, start=1):
        lines.append("  " + str(index) + ". " + label + " - " + catalog.requirement_line(_key))
    ctx.emit("\n".join(lines))
    answer = ctx.ask("Number: ").strip()
    if not answer:
        return "Nothing was chosen. Nothing was downloaded."
    if not answer.isdigit() or not (1 <= int(answer) <= len(catalog.SMALL_LOCAL)):
        return "That is not one of the numbers, so nothing was chosen."
    key, label, _command = catalog.SMALL_LOCAL[int(answer) - 1]
    ctx.config.set("ai_provider", "ollama")
    ctx.config.set("ai_model", key)
    return ("Chosen: " + label + ". The provider is now ollama and the model is " + key + ". "
            "Nothing has been downloaded yet: type pull " + key + " to fetch it, and it will ask "
            "first. You need Ollama installed yourself, from https://ollama.com/download.")


@registry.command(
    "setup",
    "Chooses where the model runs and sets it up: a small one here, or a provider with a key.",
    "setup [again | ollama]",
    category="ai",
    aliases=("firstrun", "getstarted"),
    example="setup",
)
def cmd_setup(ctx, args):
    if args and args[0].strip().lower() in {"ollama", "local"}:
        ctx.emit(OLLAMA_STEPS)
        return ok("The Ollama steps are on the screen. Nothing was installed or downloaded.")
    again = bool(args) and args[0].strip().lower() in {"again", "reset", "redo"}
    key = str(ctx.config.get("ai_key") or "").strip()
    model = str(ctx.config.get("ai_model") or "").strip()
    provider = ai.provider_of(ctx.config)
    if key and model and not again:
        return ok(
            "Nothing to do: a key is already set for " + provider + " (" + ai.mask(key)
            + ") and the model is " + model + ". Type ask followed by a question to use it. "
            "To go through this again, type: setup again"
        )
    if not again:
        where = _where_to_run(ctx)
        if where == "local":
            return ok(_choose_small_local(ctx))
        if where == "remote":
            ctx.emit("A provider needs a key of your own. The steps are next. "
                     + catalog.remote_route())
    ctx.emit(
        "You already have GitHub, so this works without paying for anything.\n"
        "GitHub Models answers questions with the account you have, and the key is a "
        "GitHub token that you make once.\n\n"
        "1. Open this page, signed in as yourself: https://github.com/settings/tokens\n"
        "2. Choose Generate new token, and tick the box that mentions models.\n"
        "3. Copy the token it shows you. It is shown once, so keep it somewhere safe.\n\n"
        "If you have the GitHub command line tool, one line prints a token you can paste:\n"
        "  gh auth token\n\n"
        "The token is kept in your settings file, is shown only masked, and is never "
        "written to the log or to the report. It is visible on the screen while you paste it."
    )
    pasted = ctx.ask("Paste the token and press Enter, or just press Enter to leave it for later: ").strip()
    if not pasted:
        return ok(
            "Nothing was saved. When you have the token: settings set ai_key YOUR_TOKEN, "
            "then settings set ai_model openai/gpt-4o-mini, or run setup again."
        )
    if provider == "ollama":
        ctx.config.set("ai_provider", ai.DEFAULT_PROVIDER)
    ctx.config.set("ai_key", pasted)
    if not model:
        ctx.config.set("ai_model", ai.EXAMPLES[ai.DEFAULT_PROVIDER])
    return ok(
        "Saved. The key is " + ai.mask(pasted) + " and the model is "
        + str(ctx.config.get("ai_model")) + ". "
        "aimodel shows the whole setup, and ask tests it for real. "
        "For example: ask what is a good way to practise typing"
    )


@registry.command(
    "pull",
    "Downloads a model onto this computer. Only for the local provider, and it asks first.",
    "pull <model name>",
    category="ai",
    aliases=("pullmodel",),
    example="pull llama3.2",
)
def cmd_pull(ctx, args):
    if ai.provider_of(ctx.config) != "ollama":
        return fail(
            "Models are not downloaded onto this computer. The provider is "
            + ai.provider_of(ctx.config)
            + ", which runs the model for you. "
            + ai.setup_hint(ctx.config)
        )
    name = " ".join(args).strip()
    if not name:
        return fail("Which model? For example: pull llama3.2")

    if not ctx.confirm(
        "This downloads the model "
        + name
        + " onto this computer. A model is usually one to five gigabytes on disk, "
        "and needs several gigabytes of memory to run, so a small laptop may not "
        "manage it. The remote provider needs none of that."
    ):
        return ok("Cancelled. Nothing was downloaded.")

    return ok(_download_and_choose(ctx, name))


def _same_model_over_the_api(ctx, name: str) -> str:
    """Name the API route for a model that will not run here, and use it when a key is there."""
    provider, model = catalog.api_route_for(name)
    if not provider:
        return ("No provider here serves the same model today, so there is no API route for "
                "this one: choose another model with use, or a provider under \"If a local "
                "model fails\" in the settings.")
    head = "The same model is served over the API as " + provider + "'s " + model + "."
    if not str(ctx.config.get("ai_key") or "").strip():
        try:
            ctx.config.set("ai_fallback_provider", provider)
            ctx.config.set("ai_fallback_model", model)
            ctx.config.save()
        except (OSError, ValueError):
            pass
        return (head + " There is no key for " + provider + " yet, so nothing was sent: type "
                "apikey for its page, and a question will go there instead.")
    saved = (ai.provider_of(ctx.config), str(ctx.config.get("ai_model") or ""))
    try:
        ctx.config.set("ai_provider", provider)
        ctx.config.set("ai_model", model)
        ai.ask("Say ready.", ctx.config, _timeout(ctx))
    except ai.AIError as exc:
        try:
            ctx.config.set("ai_provider", saved[0])
            ctx.config.set("ai_model", saved[1])
        except (KeyError, ValueError):
            pass
        return (head + " It was tried there and did not answer either (" + str(exc)
                + "), so nothing was changed.")
    try:
        ctx.config.set("ai_fallback_provider", provider)
        ctx.config.set("ai_fallback_model", model)
        ctx.config.save()
    except (OSError, ValueError):
        pass
    return (head + " It answered there, so the chosen model is now that one: questions go to "
            + provider + " instead of this computer.")


def _download_and_choose(ctx, name: str) -> str:
    """Download a model, choose it, and say whether it answers. Shared by pull and download."""
    was = (ai.provider_of(ctx.config), str(ctx.config.get("ai_model") or ""))
    try:
        ctx.config.set("ai_provider", "ollama")
    except (KeyError, ValueError):
        pass
    try:
        status = ai.pull(name, ctx.config)
    except ai.AIError as exc:
        try:
            ctx.config.set("ai_provider", was[0])
            ctx.config.set("ai_model", was[1])
        except (KeyError, ValueError):
            pass
        return ("The model could not be downloaded: " + str(exc) + ". Ollama has to be "
                "installed and running first, from https://ollama.com/download. Nothing was "
                "changed. " + ai.setup_hint(ctx.config))
    try:
        ctx.config.set("ai_model", name)
        ctx.config.save()
    except (OSError, ValueError):
        pass
    words = "The model " + name + " is downloaded and is now the chosen model: " + status + "."
    try:
        ai.ask("Say ready.", ctx.config, timeout=60)
    except ai.AIError as exc:
        fallback = str(ctx.config.get("ai_fallback_provider") or "").strip()
        words += " It was installed, but it did not answer here (" + str(exc) + "). "
        route = _same_model_over_the_api(ctx, name)
        if route:
            return words + route
        if fallback:
            words += ("A question will go to " + fallback + " instead, because that is what "
                      "\"If a local model fails\" in the settings names.")
        else:
            words += ("Choose a provider under \"If a local model fails\" in the settings, or "
                      "ask through a provider instead, so a question still gets an answer.")
        return words
    return words + " It answered a test question, so it is working."


def download_model(ctx, name: str) -> str:
    """Download and set up one model, for the window's Download button."""
    return _download_and_choose(ctx, name)


@registry.command(
    "download",
    "Downloads a model, sets it up by itself, and says whether it answers.",
    "download [model name]",
    category="ai",
    aliases=("downloadmodel", "getmodel"),
    example="download llama3.2:1b",
)
def cmd_download(ctx, args):
    """One path: pick a model, it downloads, it becomes the model, and it is tried."""
    name = " ".join(args).strip()
    if not name:
        lines = ["Which model should be downloaded and set up?"]
        for index, (key, label, _command) in enumerate(catalog.SMALL_LOCAL, start=1):
            lines.append("  " + str(index) + ". " + label + " - " + catalog.requirement_line(key))
        ctx.emit("\n".join(lines))
        answer = ctx.ask("Number, or the model name: ").strip()
        if not answer:
            return ok("Nothing was chosen, so nothing was downloaded.")
        if answer.isdigit() and 1 <= int(answer) <= len(catalog.SMALL_LOCAL):
            name = catalog.SMALL_LOCAL[int(answer) - 1][0]
        else:
            name = answer
    if not ctx.confirm(
        "This downloads the model " + name + " onto this computer, sets it up, and tries it. "
        "A model is one to eight gigabytes on disk and needs several gigabytes of memory, so a "
        "small laptop may not manage it. If it will not run, a question goes to the same model "
        "over the API where one exists, or to the provider chosen under \"If a local model "
        "fails\" in the settings."
    ):
        return ok("Cancelled. Nothing was downloaded.")
    return ok(_download_and_choose(ctx, name))


@registry.command(
    "use",
    "Chooses a light model or a heavy one, and sends it where it can actually run.",
    "use [light | heavy | download | api] [model name]",
    category="ai",
    aliases=("weight", "pick"),
    example="use api gemma3:4b",
)
def cmd_use(ctx, args):
    """One switch per model: light runs here, heavy goes to the provider that hosts it."""
    from .. import catalog

    words = [word.strip() for word in args if word.strip()]
    which = ""
    named = ""
    route_wanted = ""
    if words and words[0].lower() in ROUTE_WORDS:
        route_wanted = ROUTE_WORDS[words[0].lower()]
        words = words[1:]
    if words and words[0].lower() in {"light", "heavy", "chhota", "bhaari"}:
        which = "heavy" if words[0].lower() in {"heavy", "bhaari"} else "light"
        named = " ".join(words[1:]).strip()
    elif words:
        named = " ".join(words).strip()
    if not which and not named:
        which = str(ctx.config.get("model_weight") or "light")
    if named:
        key = named.lower()
        listed = [str(name).lower() for entries in catalog.DOCUMENTED.values()
                  for name, _line in entries]
        if key not in catalog.REQUIREMENTS and key not in listed:
            return fail("That model is not in the table. Type models to see every name.")
        which = catalog.weight_of(key)
    else:
        candidates = [name for name in catalog.REQUIREMENTS
                      if catalog.weight_of(name) == which]
        if route_wanted == "download" or (not route_wanted and which == "light"):
            candidates = [name for name in candidates
                          if catalog.how_it_runs(name) in (catalog.RUNS_DOWNLOAD,
                                                            catalog.RUNS_BOTH)]
        else:
            # Only a model whose provider really serves it today, so a heavy model
            # is never sent to a name that would come back 404.
            candidates = [name for name in candidates if catalog.api_route_for(name)[0]]
        if not candidates:
            return fail("No " + which + " model can be used right now.")
        key = candidates[0]
    runs = catalog.how_it_runs(key)
    route_provider, route_model = catalog.api_route_for(key)
    said = ["Chosen: " + key + ". " + catalog.requirement_line(key),
            "Runs: " + runs + "."]
    if runs == catalog.RUNS_NEITHER:
        ctx.emit("\n".join(said))
        return fail(key + " has neither a download here nor a provider that serves it, so it "
                    "cannot be used yet. Type models to see the ones that can.")
    if route_wanted == "download" and runs not in (catalog.RUNS_DOWNLOAD, catalog.RUNS_BOTH):
        ctx.emit("\n".join(said))
        return fail(key + " cannot be downloaded here, so there is no download route for it. "
                    "Its API route is: " + catalog.routes_line(key))
    if route_wanted == "api" and not route_provider:
        ctx.emit("\n".join(said))
        return fail("No provider here serves " + key + " today, so there is no API route for it. "
                    "Its download route is: " + catalog.routes_line(key))
    if route_wanted == "download":
        provider, model = "ollama", key
    elif route_wanted == "api":
        provider, model = route_provider, route_model
    elif which == "light" and runs in (catalog.RUNS_DOWNLOAD, catalog.RUNS_BOTH):
        provider, model = "ollama", key
    elif route_provider:
        provider, model = route_provider, route_model
    elif catalog.host_of(key):
        ctx.emit("\n".join(said))
        return fail("No provider here serves " + key + " today, so there is no name to send "
                    "it to. Type models to see the ones that are served.")
    else:
        provider, model = "ollama", key
    try:
        ctx.config.set("model_weight", which)
        ctx.config.set("ai_provider", provider)
        ctx.config.set("ai_model", model)
        ctx.config.save()
    except (OSError, ValueError) as exc:
        return fail("The choice could not be saved: " + str(exc))
    said.append("Provider: " + provider + (" - ask for it there as " + model
                                            if model != key else "") + ".")
    said.append(catalog.routes_line(key))
    if provider == "ollama":
        said.append("It has to be downloaded first: type download " + key + ".")
    else:
        said.append("A key for " + provider + " is needed; type apikey to open its page.")
    ctx.emit("\n".join(said))
    return ok("Using " + key + ", a " + which + " model, through " + provider + ".")

@registry.command(
    "plan",
    "Turns one instruction into a short list of steps, shows the plan, and runs it on a yes.",
    "plan <what you want done>",
    category="ai",
    aliases=("steps", "chain"),
    example="plan open chrome and tell me the weather and the time",
)
def cmd_plan(ctx, args):
    """One instruction, several real steps: shown first, run on a yes, stopped on a word."""
    from .. import planner

    instruction = " ".join(args).strip()
    if not instruction:
        return fail("What should I do? For example: plan open chrome and tell me the weather")
    if not getattr(ctx, "ask", None):
        return fail("A plan needs an answer from you before it runs, and this copy cannot ask.")
    plan = planner.make_plan(
        instruction, lambda question: ai.ask(question, ctx.config), registry)
    problems = list(plan.problems)
    if problems and problems[0].startswith("the model could not be asked"):
        return fail("I could not plan that: "
                    + problems[0].split(": ", 1)[-1] + ". Nothing was done.")
    if problems:
        return fail("I cannot run that plan:\n  " + "\n  ".join(problems)
                    + "\nNothing was done.")
    shown = planner.describe(plan, registry)
    ctx.out(shown)
    try:
        reply = ctx.ask("Run this plan? yes or no: ")
    except (EOFError, KeyboardInterrupt):
        reply = ""
    said = " ".join((reply or "").strip().lower().split())
    if said not in {"yes", "y", "run", "run it", "yes please", "haan"}:
        return fail("Not run. Nothing was done.")
    from ..cli import run_line
    from .. import interrupt

    stop = getattr(ctx, "should_stop", None)
    watch = interrupt.Watch(ctx.config.path.parent / "acting.lock", extra_stop=stop)
    with watch as ready:
        if not ready:
            holder = watch.lock.who()
            return fail("Another copy of this assistant is already doing something on this "
                        "screen" + (" (process " + holder + ")" if holder else "")
                        + ", and two of them would fight over it. Nothing was done.")
        ctx.emit(watch.describe_watching())
        worked, report = planner.run(plan, lambda line: run_line(line, ctx),
                                     should_stop=watch.should_stop)
        why = watch.why()
    if why:
        report = report + "\n" + why
    return ok(report) if worked else fail(report)
