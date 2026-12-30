"""Voice Access's own commands: numbers, clicking, keys, scrolling, windows.

Every one of these acts on the screen, so every one of them says what it will
do before it does it where that could change something, and says plainly when
it cannot work here.
"""
from __future__ import annotations

import re

from .. import proc, uia, voiceaccess, winutil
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
    "tripleclick",
    "Triple clicks a control by its number or name, which selects a whole line or paragraph.",
    "tripleclick <number or name>",
    category="voice",
    aliases=("threeclick",),
    example="tripleclick 4",
)
def cmd_tripleclick(ctx, args):
    problem = _needs_windows()
    if problem:
        return problem
    target = " ".join(args).strip()
    return _click_target(ctx, target, "triple clicks", count=3)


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
    "press <keys> [times]",
    category="voice",
    aliases=("hotkey",),
    example="press control s",
)
def cmd_press(ctx, args):
    problem = _needs_windows()
    if problem:
        return problem
    words = [word for word in args if word.strip()]
    if words and words[-1].strip().lower() == "times":
        words.pop()
    times = 1
    if len(words) > 1 and (words[-1].isdigit() or words[-1].isalpha()):
        counted = voiceaccess.small_count(words[-1], 0)
        if counted:
            words.pop()
            times = max(1, min(50, counted))
    keys = " ".join(words).strip()
    if not keys:
        return fail("Which keys? For example: press control s")
    said = uia.press(keys, times=times)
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
    # "switch to chrome" arrives as "to chrome", and "switch window" as "window".
    # The words that only point at the window are taken off here, so the name
    # that is searched for is the name of the program.
    title = re.sub(r"^(?:to|the|my)\s+", "", title, flags=re.IGNORECASE).strip()
    title = re.sub(r"\s+(?:window|app|program)$", "", title, flags=re.IGNORECASE).strip()
    if not title or title.lower() in ("window", "this", "that", "it"):
        return fail("Which window should I switch to? Say switch to and its name.")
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
    title = re.sub(r"^(?:the|this|that)\s+", "", title, flags=re.IGNORECASE).strip()
    front = title.lower() in ("", "window", "this", "that", "it", "app", "program")
    if front:
        # "Close the window" means the one in front, and it is named from its
        # own title so the question says which window is about to go.
        title = uia.foreground_title() or "the window that has focus"
    if not ctx.confirm("This closes " + title + ", and anything unsaved in it may be lost."):
        return ok("Cancelled. Nothing was closed.")
    if not front:
        said = uia.activate(title)
        if said.lower().startswith("no window"):
            return fail(said)
    keys = uia.press("alt f4")
    if keys.lower().startswith("the keys could not"):
        return fail(keys)
    from .. import followup

    return ok(followup.after_closing(title, "Asked " + title + " to close."))


#: What each window word does. The three that need the real Windows key are
#: marked, because SendKeys' "win" is Control Escape and would do something else.
WINDOW_KEYS = {
    "minimise": ("press", "alt space n"),
    "minimize": ("press", "alt space n"),
    "maximise": ("press", "alt space x"),
    "maximize": ("press", "alt space x"),
    "restore": ("press", "alt space r"),
    "restore the window": ("press", "alt space r"),
    "snap left": ("win", "left"),
    "snap right": ("win", "right"),
    "snap up": ("win", "up"),
    "snap down": ("win", "down"),
    "move left": ("win", "left"),
    "move right": ("win", "right"),
    "show desktop": ("win", "d"),
    "go to desktop": ("win", "d"),
    "task view": ("win", "tab"),
    "switch": ("press", "alt tab"),
    "next": ("press", "alt tab"),
    "previous": ("press", "alt shift tab"),
    "maximise all": ("win", "up"),
}


@registry.command(
    "window",
    "Minimises, maximises, restores, snaps, switches or shows the desktop.",
    "window <minimise | maximise | restore | snap left | snap right | task view | show desktop | switch>",
    category="voice",
    aliases=("windowaction",),
    example="window snap left",
)
def cmd_window(ctx, args):
    problem = _needs_windows()
    if problem:
        return problem
    action = " ".join(args).strip().lower()
    if not action:
        return fail("What should the window do? Say window snap left, window maximise, "
                    "window restore, window task view or window show desktop.")
    how = WINDOW_KEYS.get(action)
    if how is None:
        return fail("I do not know that window action. I can minimise, maximise, restore, "
                    "snap left, right, up or down, switch, show the task view, or show the desktop.")
    kind, keys = how
    said = uia.win_key(keys) if kind == "win" else uia.press(keys)
    if said.lower().startswith(("the keys could not", "i do not know", "which keys")):
        return fail(said)
    return ok("Done: " + action + ".")


@registry.command(
    "media",
    "Plays, pauses or skips what is playing, with the media keys.",
    "media <play | pause | next | previous | stop>",
    category="voice",
    aliases=("playback",),
    example="media next",
)
def cmd_media(ctx, args):
    problem = _needs_windows()
    if problem:
        return problem
    action = " ".join(args).strip().lower() or "play pause"
    said = uia.media(action)
    if said.lower().startswith(("the media key could not", "say media")):
        return fail(said)
    return ok("Done: media " + action + ".")


@registry.command(
    "keyboard",
    "Shows or hides the on-screen keyboard, for typing with the pointer.",
    "keyboard <show | hide>",
    category="voice",
    aliases=("osk",),
    example="keyboard show",
)
def cmd_keyboard(ctx, args):
    problem = _needs_windows()
    if problem:
        return problem
    action = (args[0].strip().lower() if args else "show")
    if action in ("hide", "off", "close"):
        try:
            done = proc.run(["taskkill", "/im", "osk.exe", "/f"], capture_output=True,
                            text=True, timeout=15)
        except Exception as exc:
            return fail("The on-screen keyboard could not be closed: " + str(exc))
        if done.returncode != 0:
            return ok("The on-screen keyboard was not open.")
        return ok("The on-screen keyboard is closed.")
    worked, said = winutil.start_process(["osk.exe"])
    if not worked:
        return fail(said)
    return ok("The on-screen keyboard is open.")


@registry.command(
    "front",
    "Says which window has focus, so you know where the next command acts.",
    "front",
    category="voice",
    aliases=("infront", "whichwindow"),
    example="front",
)
def cmd_front(ctx, args):
    problem = _needs_windows()
    if problem:
        return problem
    title = uia.foreground_title()
    if not title:
        return ok("I could not read the title of the window in front.")
    return ok("In front: " + title + ".")


@registry.command(
    "readwindow",
    "Reads out the window that has focus: its title, then what is on it.",
    "readwindow",
    category="voice",
    aliases=("readout",),
    example="readwindow",
)
def cmd_readwindow(ctx, args):
    problem = _needs_windows()
    if problem:
        return problem
    title, names, error = uia.read_window()
    if error:
        return fail(error)
    if not title and not names:
        return ok("There was nothing on that window I could read.")
    said = ("The window in front is " + title + ". " if title else "The window in front. ")
    if not names:
        return ok(said + "There was nothing else on it I could read.")
    return ok(said + "On it: " + "; ".join(names) + ".")


@registry.command(
    "screenshot",
    "Takes a picture of the screen, or of the window in front, and says where it is.",
    "screenshot [window]",
    category="voice",
    aliases=("screengrab",),
    example="screenshot",
)
def cmd_screenshot(ctx, args):
    problem = _needs_windows()
    if problem:
        return problem
    asked = " ".join(args).strip().lower()
    window_only = asked in ("window", "the window", "this window", "the window in front")
    where = uia.screenshot(whole_screen=not window_only)
    if where.lower().startswith(("the picture could not", "this needs windows")):
        return fail(where)
    return ok("Saved " + where + ".")


@registry.command(
    "clipboard",
    "Reads out what was last copied.",
    "clipboard",
    category="system",
    aliases=("whatiscopied", "readclipboard"),
    example="clipboard",
)
def cmd_clipboard(ctx, args):
    worked, said = winutil.read_clipboard()
    if not worked:
        return fail("I could not read the clipboard: " + said + ".")
    text = " ".join((said or "").split())
    if not text:
        return ok("The clipboard is empty.")
    if len(text) > 600:
        text = text[:600] + ", and more"
    return ok("On the clipboard: " + text)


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
