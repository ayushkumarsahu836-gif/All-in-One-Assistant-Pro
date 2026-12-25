"""Speaking typed text, and typing into other windows."""
from __future__ import annotations

from .. import gate, winutil
from ..registry import registry
from ..result import fail, ok


@registry.command(
    "bolo",
    "Speaks the words you type, so you can test the voice.",
    "bolo <text>",
    category="voice",
    aliases=("say", "speaktext"),
    example="bolo this is a test",
)
def cmd_bolo(ctx, args):
    text = " ".join(args).strip()
    if not text:
        return fail("What should I say? For example: bolo this is a test")
    if not ctx.speaker.enabled:
        return fail("The voice is off. Turn it on with: speak on")
    return ok(text)


@registry.command(
    "type",
    "Types text into the window that has focus. Off by default.",
    "type <text>",
    category="voice",
    danger=True,
    aliases=("typeinto",),
)
def cmd_type(ctx, args):
    if not ctx.config.get("allow_typing"):
        return fail(
            "Typing into other windows is turned off by default, so nothing was typed. "
            "It stays off until you turn it on with: settings set allow_typing yes"
        )
    text = " ".join(args)
    if not text:
        return fail("What should I type?")
    if not winutil.have_module("pyautogui"):
        return fail("Typing needs the pyautogui package. Install it with: pip install pyautogui")
    if gate.has_line_break(text):
        # A line break presses Return in the middle of the text, which in a message
        # or an email sends it. A yes is too easy to give by reflex for that.
        if not ctx.typed_confirm(
                "SEND",
                "This text has a line break in it, so the Return key is pressed part way "
                "through: in a message or an email that sends it. It types into whichever "
                "window has focus right now, so switch to the right window first."):
            return ok("Cancelled. Nothing was typed.")
    elif not ctx.confirm("This types into whichever window has focus right now. Switch to the right window first."):
        return ok("Cancelled. Nothing was typed.")
    try:
        import pyautogui  # type: ignore

        pyautogui.typewrite(text, interval=0.02)
    except Exception as exc:
        return fail("Typing failed: " + str(exc))
    return ok("Typed " + str(len(text)) + " characters into the window that had focus.")


@registry.command(
    "typein",
    "Types text and presses Enter, in one step, for a search box or a chat.",
    "typein <text>",
    category="voice",
    aliases=("typeenter", "typeandenter"),
    example="typein weather in baripada",
)
def cmd_typein(ctx, args):
    # The line break is what presses Enter, so it goes through the same gate a
    # typed line break does: in a message or an email that sends it.
    return cmd_type(ctx, list(args) + ["\n"])
