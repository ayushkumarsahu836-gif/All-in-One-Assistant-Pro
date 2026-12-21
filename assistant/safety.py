"""Confirmation helpers for anything that changes the machine."""
from __future__ import annotations

YES_WORDS = {"yes", "y"}


def confirm(context, question: str) -> bool:
    """A yes or no question. Only an explicit yes counts."""
    answer = context.ask(question + " Type yes and press Enter to go ahead, or just press Enter to cancel. ")
    return (answer or "").strip().lower() in YES_WORDS


def typed_confirm(context, phrase: str, question: str) -> bool:
    """Require the exact word, so a stray Enter can never do damage."""
    answer = context.ask(question + " To confirm, type " + phrase + " and press Enter. ")
    return (answer or "").strip().upper() == phrase.upper()
