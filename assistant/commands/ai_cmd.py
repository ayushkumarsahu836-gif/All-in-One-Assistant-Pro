"""Asking a model that runs on this computer, and choosing which one."""
from __future__ import annotations

from .. import ai
from ..registry import registry
from ..result import fail, ok


def _no_model_message(detail: str = "") -> str:
    message = "No local AI model is set up yet, so there is no answer to give."
    if detail:
        message += " The reason: " + detail + "."
    return message + " " + ai.SETUP_HINT + ". Nothing was sent anywhere."


def _model_from_settings(ctx) -> str:
    return str(ctx.config.get("ai_model") or "").strip()


def _endpoint(ctx) -> str:
    return ai.endpoint_of(ctx.config.get("ai_endpoint"))


def _timeout(ctx) -> float:
    try:
        return float(ctx.config.get("ai_timeout"))
    except (TypeError, ValueError):
        return float(ai.DEFAULT_TIMEOUT)


@registry.command(
    "ask",
    "Asks a model running on this computer, and speaks the answer.",
    "ask <question>",
    category="ai",
    aliases=("question", "poocho"),
    example="ask what is a good way to practise typing",
)
def cmd_ask(ctx, args):
    question = " ".join(args).strip()
    if not question:
        return fail("What should I ask? For example: ask what is a good way to practise typing")

    model = _model_from_settings(ctx)
    if not model:
        try:
            available = ai.models(_endpoint(ctx))
        except ai.AIError as exc:
            return fail(_no_model_message(str(exc)))
        if not available:
            return fail(_no_model_message("the server has no model downloaded"))
        if len(available) > 1:
            return fail(
                "Several models are available: "
                + ", ".join(available)
                + ". Choose one with menu, item 5, or with: settings set ai_model "
                + available[0]
                + ". Nothing was asked yet."
            )
        model = available[0]
        try:
            ctx.config.set("ai_model", model)
            ctx.config.save()
        except (OSError, ValueError):
            pass

    try:
        answer = ai.ask(question, model, _endpoint(ctx), _timeout(ctx))
    except ai.AIError as exc:
        return fail(
            "The model could not answer: " + str(exc) + ". " + ai.SETUP_HINT + " Nothing was invented."
        )
    return ok(answer)


@registry.command(
    "models",
    "Lists the AI models on this computer, and which one is chosen.",
    "models",
    category="ai",
    aliases=("aimodels", "llms"),
)
def cmd_models(ctx, args):
    chosen = _model_from_settings(ctx) or "none chosen yet"
    try:
        available = ai.models(_endpoint(ctx))
    except ai.AIError as exc:
        return fail(_no_model_message(str(exc)))
    if not available:
        return fail(_no_model_message("the server has no model downloaded"))
    lines = ["Models on this computer. Chosen: " + chosen, ""]
    for name in available:
        lines.append("  " + name)
    lines.append("")
    lines.append("Choose one with menu, item 5, or: settings set ai_model " + available[0])
    return ok("\n".join(lines), speak=str(len(available)) + " models are available. The list is on the screen.")
