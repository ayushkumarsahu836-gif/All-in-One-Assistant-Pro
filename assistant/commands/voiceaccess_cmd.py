"""Voice Access's own commands: numbers, clicking, keys, scrolling, windows.

Every one of these acts on the screen, so every one of them says what it will
do before it does it where that could change something, and says plainly when
it cannot work here.
"""
from __future__ import annotations

from .. import uia, voiceaccess, winutil
from ..registry import registry
from ..result import fail, ok


def _needs_windows() -> object:
    if winutil.is_windows():
        return None
    return fail("Driving the screen needs Windows, and this is not Windows. Nothing was done.")


@registry.command(
    "numbers",
    "Numbers everything on screen, so anything can be chosen by saying its number.",
    "numbers [hide]",
    category="voice",
    aliases=("shownumbers", "shownumbershere"),
    example="numbers",
)
def cmd_numbers(ctx, args):
    problem = _needs_windows()
    if problem:
        return problem
    if args and args[0].strip().lower() in ("hide", "off", "close"):
        return ok("The numbers are hidden.")
    controls, error = uia.show_numbers()
    if error:
        return fail(error)
    if not controls:
        return ok("There was nothing on screen to number. Open a window and say numbers again.")
    lines = [control.describe() for control in controls]
    ctx.emit("Numbers on screen: " + "; ".join(lines))
    return ok("I numbered " + str(len(controls)) + " things. Say click and the number. "
              + "; ".join(lines))


def _click_target(ctx, target: str, verb: str, button: str = "left", count: int = 1,
                  note: str = ""):
    """One click on a control by its number or its name, after saying what it does.

    Every click of every kind comes through here, so the words, the gate's typed
    word and the message afterwards cannot drift apart between a click, a double
    click and a right click.
    """
    if not target:
        return fail("What should I click? Say click 4, or click save.")
    if not getattr(ctx, "gate_asked", False):
        question = ("This " + verb + " " + target
                    + " in the window that has focus right now." + note)
        if not ctx.confirm(question):
            return ok("Cancelled. Nothing was clicked.")
    said = (uia.click_number(int(target), button=button, count=count) if target.isdigit()
            else uia.click_name(target, button=button, count=count))
    if said.lower().startswith(("i could not", "the click could not", "there was no")):
        return fail(said)
    return ok(said)


@registry.command(
    "click",
    "Clicks a control by its number from numbers, or by its name.",
    "click <number or name>",
    category="voice",
    aliases=("tap", "choose"),
    example="click 4",
)
def cmd_click(ctx, args):
    problem = _needs_windows()
    if problem:
        return problem
    target = " ".join(args).strip()
    return _click_target(ctx, target, "clicks")


@registry.command(
    "doubleclick",
    "Double clicks a control by its number or name, which is how an item in a list is opened.",
    "doubleclick <number or name>",
    category="voice",
    aliases=("dblclick",),
    example="doubleclick 4",
)
def cmd_doubleclick(ctx, args):
    problem = _needs_windows()
    if problem:
        return problem
    target = " ".join(args).strip()
    return _click_target(ctx, target, "double clicks", count=2)


@registry.command(
    "rightclick",
    "Right clicks a control by its number or name, which opens its menu.",
    "rightclick <number or name>",
    category="voice",
    aliases=("contextmenu",),
    example="rightclick 4",
)
def cmd_rightclick(ctx, args):
    problem = _needs_windows()
    if problem:
        return problem
    target = " ".join(args).strip()
    return _click_target(ctx, target, "right clicks", button="right",
                         note=" That opens its menu.")


@registry.command(
    "press",
    "Presses keys in the window that has focus, for example press control s.",
    "press <keys>",
    category="voice",
    aliases=("hotkey",),
    example="press control s",
)
def cmd_press(ctx, args):
    problem = _needs_windows()
    if problem:
        return problem
    keys = " ".join(args).strip()
    if not keys:
        return fail("Which keys? For example: press control s")
    said = uia.press(keys)
    if said.lower().startswith(("the keys could not", "which keys")):
        return fail(said)
    return ok(said)


@registry.command(
    "scroll",
    "Scrolls the window that has focus, up or down.",
    "scroll <up | down> [times]",
    category="voice",
    example="scroll down 3",
)
def cmd_scroll(ctx, args):
    problem = _needs_windows()
    if problem:
        return problem
    if not args:
        return fail("Say scroll up or scroll down.")
    times = 3
    if len(args) > 1 and str(args[1]).isdigit():
        times = int(args[1])
    said = uia.scroll(args[0], times)
    if said.lower().startswith(("the window could not", "say scroll")):
        return fail(said)
    return ok(said)


@registry.command(
    "switchto",
    "Brings the window with that name to the front.",
    "switchto <window name>",
    category="voice",
    aliases=("switch", "activate", "focus"),
    example="switchto notepad",
)
def cmd_switchto(ctx, args):
    problem = _needs_windows()
    if problem:
        return problem
    title = " ".join(args).strip()
    if not title:
        return fail("Which window should I switch to?")
    said = uia.activate(title)
    if said.lower().startswith(("no window", "the window could not", "which window")):
        return fail(said)
    return ok(said)


@registry.command(
    "closewindow",
    "Closes the window with that name, after a yes.",
    "closewindow <window name>",
    category="voice",
    aliases=("closeapp",),
    danger=True,
    example="closewindow notepad",
)
def cmd_closewindow(ctx, args):
    problem = _needs_windows()
    if problem:
        return problem
    title = " ".join(args).strip()
    if not title:
        return fail("Which window should I close?")
    if not ctx.confirm("This closes " + title + ", and anything unsaved in it may be lost."):
        return ok("Cancelled. Nothing was closed.")
    said = uia.activate(title)
    if said.lower().startswith("no window"):
        return fail(said)
    keys = uia.press("alt f4")
    if keys.lower().startswith("the keys could not"):
        return fail(keys)
    return ok("Asked " + title + " to close.")


@registry.command(
    "brightness",
    "Turns the screen brightness up or down.",
    "brightness <up | down> [steps]",
    category="system",
    example="brightness down",
)
def cmd_brightness(ctx, args):
    problem = _needs_windows()
    if problem:
        return problem
    if not args:
        return fail("Say brightness up or brightness down.")
    steps = 10
    if len(args) > 1 and str(args[1]).isdigit():
        steps = int(args[1])
    said = uia.brightness(args[0], steps)
    if said.lower().startswith(("the brightness could not", "say brightness")):
        return fail(said)
    return ok(said)


@registry.command(
    "wifi",
    "Turns the wireless adapter on or off.",
    "wifi <on | off>",
    category="system",
    aliases=("wireless",),
    example="wifi off",
)
def cmd_wifi(ctx, args):
    if not args or args[0].lower() not in ("on", "off"):
        # Typing just "wifi" asks about the network, which is what most people
        # mean by it. Switching the adapter needs the word on or off.
        from .tools_cmd import cmd_network

        return cmd_network(ctx, [])
    problem = _needs_windows()
    if problem:
        return problem
    on = args[0].lower() == "on"
    if not ctx.confirm("This turns Wi-Fi " + ("on" if on else "off") + ", which may drop a "
                       "connection in use."):
        return ok("Cancelled. Wi-Fi was left as it was.")
    said = uia.wifi(on)
    if said.lower().startswith(("the wireless adapter could not", "there is no wireless")):
        return fail(said)
    return ok(said)


@registry.command(
    "sleep",
    "Puts the computer to sleep.",
    "sleep",
    category="system",
    aliases=("hibernate",),
    danger=True,
)
def cmd_sleep(ctx, args):
    problem = _needs_windows()
    if problem:
        return problem
    if not bool(ctx.config.get("allow_power_actions")):
        return fail("Power actions are off by default, so nothing happened. Turn them on "
                    "with: settings set allow_power_actions yes")
    if not ctx.confirm("This puts the computer to sleep now."):
        return ok("Cancelled. Nothing happened.")
    code, _out, err = winutil.run_powershell(
        "rundll32.exe powrprof.dll,SetSuspendState 0,1,0", timeout=30)
    if code != 0:
        return fail("The computer did not go to sleep. " + (err or "").strip())
    return ok("Going to sleep.")


@registry.command(
    "voiceaccess",
    "Lists the Voice Access words this assistant understands.",
    "voiceaccess",
    category="voice",
    aliases=("vacommands",),
)
def cmd_voiceaccess(ctx, args):
    return ok(voiceaccess.describe())


@registry.command(
    "hearing",
    "Says whether the hearing engine is installed, or installs its model.",
    "hearing [install | status]",
    category="voice",
    aliases=("installhearing",),
    example="hearing install",
)
def cmd_hearing(ctx, args):
    from .. import hearing

    action = (args[0].strip().lower() if args else "status")
    if action in ("install", "setup", "download"):
        if hearing.engine_present() and hearing.microphone_present():
            already = hearing.installed_models(ctx.config)
            if already:
                return ok("The hearing engine is installed, with the "
                          + ", ".join(already) + " model. " + hearing.describe(ctx.config))
        said = hearing.install_engine(ctx.config, progress=ctx.emit)
        if said.lower().startswith(("the hearing", "the engine")):
            return fail(said)
        return ok(said)
    if action not in ("status", "check", ""):
        return fail("Say hearing, or hearing install.")
    lines = [hearing.describe(ctx.config)]
    missing = hearing.engine_missing_message()
    if missing:
        lines.append(missing)
    installed = hearing.installed_models(ctx.config)
    lines.append("Models installed here: " + (", ".join(installed) if installed else "none")
                 + ". Press Install hearing, or say hearing install, to get one.")
    return ok(" ".join(lines))
