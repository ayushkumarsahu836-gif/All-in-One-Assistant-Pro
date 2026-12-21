"""Asking a model that lives somewhere else, and choosing which one."""
from __future__ import annotations

from pathlib import Path

from .. import ai, catalog, modeltools
from ..registry import registry
from ..result import fail, ok


def _missing(ctx, reason: str = "") -> str:
    provider = ai.provider_of(ctx.config)
    message = "No AI model is set up yet, so there is no answer to give."
    if reason:
        message += " The reason: " + reason + "."
    return message + " " + ai.setup_hint(ctx.config) + " Nothing was sent anywhere."


def _timeout(ctx) -> float:
    try:
        return float(ctx.config.get("ai_timeout"))
    except (TypeError, ValueError):
        return float(ai.DEFAULT_TIMEOUT)


def _chat_store(ctx) -> ai.ChatStore:
    return ai.ChatStore(Path(ctx.config.path).parent / "chat.json")


@registry.command(
    "ask",
    "Asks the model you chose, and speaks the answer.",
    "ask <question>",
    category="ai",
    aliases=("question", "poocho"),
    example="ask what is a good way to practise typing",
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
        return fail("The model could not answer: " + str(exc) + ". " + ai.setup_hint(ctx.config) + " Nothing was invented.")
    model = str(ctx.config.get("ai_model") or "").strip()
    provider = ai.provider_of(ctx.config)
    which = "Answered by " + (model or "the provider's default model") + " at " + provider + "."
    if actions:
        done = ["It ran " + name + ": " + words for name, words, _worked in actions]
        return ok(which + "\n" + "\n".join(done) + "\n\n" + answer)
    return ok(which + "\n\n" + answer)


@registry.command(
    "chat",
    "Talks with the model, remembering the conversation: chat how do I ...",
    "chat <message> | chat clear",
    category="ai",
    aliases=("talk", "baat"),
    example="chat how do I practise typing",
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
    try:
        answer = ai.chat(history, ctx.config, _timeout(ctx))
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
)
def cmd_models(ctx, args):
    text = catalog.report(ctx.config)
    return ok(text, speak="The model list is on the screen.")


@registry.command(
    "setup",
    "Walks you through the one thing the AI needs: a GitHub token. Free with the GitHub account you already have.",
    "setup [again]",
    category="ai",
    aliases=("firstrun", "getstarted"),
    example="setup",
)
def cmd_setup(ctx, args):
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
    aliases=("downloadmodel", "getmodel"),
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

    try:
        status = ai.pull(name, ctx.config)
    except ai.AIError as exc:
        return fail("The model could not be downloaded: " + str(exc) + ". " + ai.setup_hint(ctx.config))
    try:
        ctx.config.set("ai_model", name)
        ctx.config.save()
    except (OSError, ValueError):
        pass
    return ok("The model " + name + " is ready: " + status + ". It is now the chosen model.")
