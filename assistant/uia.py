"""Driving the screen the way Windows' own Voice Access does.

Everything here goes through Windows itself: UI Automation to find what is on
screen, the keyboard and the mouse to act on it. Nothing is guessed from a
screenshot and nothing is read from another program's memory.

The rules this module keeps:

* a name or a number always refers to something that was listed a moment ago,
  so a number cannot mean a different control than the one he heard;
* nothing here types into, clicks or closes anything without the command that
  asked for it having said what it will do;
* on a machine that is not Windows, every function says so in words instead of
  failing quietly.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from typing import List, Optional, Tuple

from . import winutil

#: How many controls are listed at once. A voice list longer than this is not a
#: list anybody can hold in their head.
MAX_NUMBERS = 60


@dataclass
class Control:
    """One thing on screen, with the number it was given."""

    number: int
    name: str
    kind: str
    x: int
    y: int

    def describe(self) -> str:
        return str(self.number) + ": " + self.name + " (" + self.kind + ")"


#: The last list of controls, so a number said afterwards means the same thing.
_LAST: List[Control] = []


def available() -> bool:
    """Whether the screen can be driven on this machine."""
    return winutil.is_windows() and bool(winutil.run_powershell)


def _ps(script: str, timeout: float = 30.0, **environment: str):
    """Run one PowerShell script, with any value passed through the environment.

    Nothing he says is ever pasted into the script: a name goes in an
    environment variable, so a quote or a semicolon in it stays a character.
    """
    merged = dict(os.environ)
    for key, value in environment.items():
        merged["AIO_" + key.upper()] = str(value)
    return winutil.run_powershell(script, timeout=timeout, env=merged)


def _needs_windows() -> Optional[str]:
    if winutil.is_windows():
        return None
    return ("This needs Windows, and this is not Windows. Nothing was done.")


#: Lists what is on screen in the window that has focus, one line per control.
NUMBERS_SCRIPT = r"""
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
$walker = [System.Windows.Automation.TreeWalker]::ControlViewWalker
$element = [System.Windows.Automation.AutomationElement]::FocusedElement
while ($element -ne $null -and $element.Current.ControlType.ProgrammaticName -ne 'ControlType.Window') {
  $element = $walker.GetParent($element)
}
if ($element -eq $null) { $element = [System.Windows.Automation.AutomationElement]::RootElement }
$all = $element.FindAll([System.Windows.Automation.TreeScope]::Descendants,
                        [System.Windows.Automation.Condition]::TrueCondition)
$number = 0
foreach ($item in $all) {
  $name = $item.Current.Name
  if ([string]::IsNullOrWhiteSpace($name)) { continue }
  if (-not $item.Current.IsEnabled) { continue }
  $box = $item.Current.BoundingRectangle
  if ($box.IsEmpty) { continue }
  $number = $number + 1
  if ($number -gt MAX_NUMBERS_HERE) { break }
  $x = [int]($box.X + $box.Width / 2)
  $y = [int]($box.Y + $box.Height / 2)
  $kind = $item.Current.ControlType.ProgrammaticName -replace 'ControlType\.', ''
  [Console]::Out.WriteLine("$number|$name|$kind|$x|$y")
}
"""

#: Finds one control by the words in its name, in the focused window.
FIND_SCRIPT = r"""
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
$walker = [System.Windows.Automation.TreeWalker]::ControlViewWalker
$element = [System.Windows.Automation.AutomationElement]::FocusedElement
while ($element -ne $null -and $element.Current.ControlType.ProgrammaticName -ne 'ControlType.Window') {
  $element = $walker.GetParent($element)
}
if ($element -eq $null) { $element = [System.Windows.Automation.AutomationElement]::RootElement }
$wanted = $env:AIO_TARGET
$all = $element.FindAll([System.Windows.Automation.TreeScope]::Descendants,
                        [System.Windows.Automation.Condition]::TrueCondition)
$best = $null
foreach ($item in $all) {
  $name = $item.Current.Name
  if ([string]::IsNullOrWhiteSpace($name)) { continue }
  if (-not $item.Current.IsEnabled) { continue }
  if ($name -eq $wanted) { $best = $item; break }
  if ($null -eq $best -and $name -like "*$wanted*") { $best = $item }
}
if ($null -eq $best) { [Console]::Out.Write("NOTFOUND"); exit 0 }
$box = $best.Current.BoundingRectangle
$invoked = $false
try {
  $pattern = $best.GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern)
  $pattern.Invoke()
  $invoked = $true
} catch { $invoked = $false }
if ($invoked) { [Console]::Out.Write("INVOKED|" + $best.Current.Name); exit 0 }
$box = $best.Current.BoundingRectangle
if ($box.IsEmpty) { [Console]::Out.Write("NOTHING"); exit 0 }
$x = [int]($box.X + $box.Width / 2)
$y = [int]($box.Y + $box.Height / 2)
[Console]::Out.Write("AT|" + $x + "|" + $y + "|" + $best.Current.Name)
"""

#: A click at a point, through the same messages the mouse sends.
CLICK_SCRIPT = r"""
$signature = '[DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);' +
             '[DllImport("user32.dll")] public static extern void mouse_event(uint flags, uint dx, uint dy, uint data, int extra);'
$mouse = Add-Type -MemberDefinition $signature -Name 'Mouse' -Namespace 'Win32' -PassThru
$null = $mouse::SetCursorPos([int]$env:AIO_X, [int]$env:AIO_Y)
Start-Sleep -Milliseconds 60
$mouse::mouse_event(0x0002, 0, 0, 0, 0)
$mouse::mouse_event(0x0004, 0, 0, 0, 0)
"""

#: Keys, sent to whatever window has focus, in the order they were asked for.
KEYS_SCRIPT = r"""
Add-Type -AssemblyName System.Windows.Forms
[System.Windows.Forms.SendKeys]::SendWait($env:AIO_KEYS)
"""

#: The mouse wheel, in the window that has focus.
SCROLL_SCRIPT = r"""
$signature = '[DllImport("user32.dll")] public static extern void mouse_event(uint flags, uint dx, uint dy, uint data, int extra);'
$mouse = Add-Type -MemberDefinition $signature -Name 'Wheel' -Namespace 'Win32' -PassThru
$steps = [int]$env:AIO_STEPS
$up = $env:AIO_DIRECTION -eq 'up'
for ($i = 0; $i -lt $steps; $i++) {
  if ($up) { $mouse::mouse_event(0x0800, 0, 0, 120, 0) } else { $mouse::mouse_event(0x0800, 0, 0, -120, 0) }
  Start-Sleep -Milliseconds 60
}
"""

#: Brings a named window to the front.
ACTIVATE_SCRIPT = r"""
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
$wanted = $env:AIO_TARGET
$root = [System.Windows.Automation.AutomationElement]::RootElement
$windows = $root.FindAll([System.Windows.Automation.TreeScope]::Children,
                         [System.Windows.Automation.Condition]::TrueCondition)
foreach ($window in $windows) {
  $name = $window.Current.Name
  if ([string]::IsNullOrWhiteSpace($name)) { continue }
  if ($name -like "*$wanted*") {
    try { $window.SetFocus() } catch { }
    [Console]::Out.Write("OK|" + $name)
    exit 0
  }
}
[Console]::Out.Write("NOTFOUND")
"""

#: Screen brightness, which Windows exposes through WMI.
BRIGHTNESS_SCRIPT = r"""
$current = (Get-CimInstance -Namespace root/wmi -ClassName WmiMonitorBrightness).CurrentBrightness
$target = [int]$env:AIO_TARGET
$target = [Math]::Max(0, [Math]::Min(100, $target))
$method = Get-CimInstance -Namespace root/wmi -ClassName WmiMonitorBrightnessMethods
$null = Invoke-CimMethod -InputObject $method -MethodName WmiSetBrightness -Arguments @{ Brightness = $target; Timeout = 1 }
[Console]::Out.Write("OK|" + $current + "|" + $target)
"""

#: The wireless adapter, switched on or off.
WIFI_SCRIPT = r"""
$wanted = $env:AIO_TARGET
$adapter = Get-NetAdapter -Physical | Where-Object { $_.InterfaceDescription -match 'Wi-Fi|Wireless|WLAN' } | Select-Object -First 1
if ($null -eq $adapter) { [Console]::Out.Write("NONE"); exit 0 }
if ($wanted -eq 'off') { Disable-NetAdapter -Name $adapter.Name -Confirm:$false }
else { Enable-NetAdapter -Name $adapter.Name -Confirm:$false }
[Console]::Out.Write("OK|" + $adapter.Name)
"""


def show_numbers(limit: int = MAX_NUMBERS) -> Tuple[List[Control], str]:
    """Number everything on screen in the window that has focus."""
    global _LAST
    problem = _needs_windows()
    if problem:
        return [], problem
    script = NUMBERS_SCRIPT.replace("MAX_NUMBERS_HERE", str(max(1, min(limit, MAX_NUMBERS))))
    try:
        code, out, err = _ps(script, timeout=30)
    except Exception as exc:
        return [], "The screen could not be read: " + str(exc)
    if code != 0:
        return [], "The screen could not be read. " + (err or "").strip()
    controls: List[Control] = []
    for line in (out or "").splitlines():
        parts = line.strip().split("|")
        if len(parts) != 5:
            continue
        try:
            controls.append(Control(int(parts[0]), parts[1], parts[2], int(parts[3]),
                                    int(parts[4])))
        except ValueError:
            continue
    _LAST = controls
    return controls, ""


def click_point(x: int, y: int) -> str:
    """Click once at a point, for a control that was listed a moment ago."""
    problem = _needs_windows()
    if problem:
        return problem
    try:
        code, _out, err = _ps(CLICK_SCRIPT, timeout=20, x=str(int(x)), y=str(int(y)))
    except Exception as exc:
        return "The click could not be sent: " + str(exc)
    if code != 0:
        return "The click could not be sent. " + (err or "").strip()
    return ""


def click_number(number: int) -> str:
    """Click control number *number* from the last list that was read out."""
    if not _LAST:
        return "There are no numbers on screen yet. Say show numbers first."
    for control in _LAST:
        if control.number == int(number):
            problem = click_point(control.x, control.y)
            if problem:
                return problem
            return "Clicked " + control.name + "."
    return "There was no number " + str(number) + " in the list. Say show numbers again."


def name_of(number: int) -> str:
    """The name of a control from the last list that was read out, or "".

    The safety gate asks this, so "click 4" can be checked against the name the
    person just heard rather than against nothing at all.
    """
    try:
        wanted = int(number)
    except (TypeError, ValueError):
        return ""
    for control in _LAST:
        if control.number == wanted:
            return control.name
    return ""


def click_name(name: str) -> str:
    """Click the control whose name is *name*, or the closest name containing it."""
    problem = _needs_windows()
    if problem:
        return problem
    wanted = (name or "").strip()
    if not wanted:
        return "Which control should I click?"
    try:
        code, out, err = _ps(FIND_SCRIPT, timeout=30, target=wanted)
    except Exception as exc:
        return "The control could not be looked for: " + str(exc)
    if code != 0:
        return "The control could not be looked for. " + (err or "").strip()
    answer = (out or "").strip()
    if answer == "NOTFOUND" or answer == "NOTHING":
        return ("I could not find anything called " + wanted + " on screen. Say show numbers "
                "to hear what is there.")
    if answer.startswith("INVOKED|"):
        return "Clicked " + answer.split("|", 1)[1] + "."
    if answer.startswith("AT|"):
        parts = answer.split("|")
        if len(parts) >= 4:
            problem = click_point(int(parts[1]), int(parts[2]))
            if problem:
                return problem
            return "Clicked " + parts[3] + "."
    return "I could not click " + wanted + "."


#: The names Windows itself uses for the keys, and what SendKeys calls them.
KEY_NAMES = {
    "control": "^", "ctrl": "^", "alt": "%", "shift": "+",
    "win": "^{ESC}", "windows": "^{ESC}", "super": "^{ESC}",
    "enter": "{ENTER}", "return": "{ENTER}", "tab": "{TAB}", "space": " ",
    "escape": "{ESC}", "esc": "{ESC}", "backspace": "{BACKSPACE}",
    "delete": "{DELETE}", "del": "{DELETE}", "insert": "{INSERT}",
    "home": "{HOME}", "end": "{END}", "page up": "{PGUP}", "page down": "{PGDN}",
    "up": "{UP}", "down": "{DOWN}", "left": "{LEFT}", "right": "{RIGHT}",
    "f1": "{F1}", "f2": "{F2}", "f3": "{F3}", "f4": "{F4}", "f5": "{F5}",
    "f6": "{F6}", "f7": "{F7}", "f8": "{F8}", "f9": "{F9}", "f10": "{F10}",
    "f11": "{F11}", "f12": "{F12}",
}

#: Keys that do something to a document, and what they are made of.
EDIT_KEYS = {
    "select all": "control a", "select everything": "control a",
    "copy": "control c", "copy that": "control c",
    "paste": "control v", "paste that": "control v",
    "cut": "control x", "cut that": "control x",
    "undo": "control z", "undo that": "control z",
    "redo": "control y", "redo that": "control y",
    "save": "control s", "save that": "control s",
    "delete that": "delete", "delete this": "delete",
    "new line": "enter", "press enter": "enter",
    "show desktop": "win d", "task view": "win tab",
    "start menu": "win", "open start": "win",
    "minimise": "alt space n", "minimize": "alt space n",
    "maximise": "alt space x", "maximize": "alt space x",
    "close this window": "alt f4", "close the window": "alt f4",
    "switch window": "alt tab", "next window": "alt tab",
}


def to_sendkeys(keys: str) -> str:
    """Turn "control shift s" into what SendKeys understands."""
    words = [word for word in (keys or "").replace("+", " ").split() if word]
    if not words:
        return ""
    modifiers = ""
    rest: List[str] = []
    for word in words:
        lowered = word.lower()
        if lowered in ("control", "ctrl", "alt", "shift") and not rest:
            modifiers += KEY_NAMES[lowered]
        else:
            rest.append(lowered)
    if not rest:
        return ""
    if len(rest) == 1:
        single = rest[0]
        if single in KEY_NAMES:
            piece = KEY_NAMES[single]
            if single in ("win", "windows", "super"):
                return modifiers + piece if modifiers else piece
            return modifiers + piece
        if len(single) == 1:
            return modifiers + single
        return modifiers + "{" + single.upper() + "}"
    return modifiers + "".join(KEY_NAMES.get(word, word) for word in rest)


def press(keys: str) -> str:
    """Send keys to the window that has focus."""
    problem = _needs_windows()
    if problem:
        return problem
    sequence = to_sendkeys(keys)
    if not sequence:
        return "Which keys should I press?"
    try:
        code, _out, err = _ps(KEYS_SCRIPT, timeout=20, keys=sequence)
    except Exception as exc:
        return "The keys could not be sent: " + str(exc)
    if code != 0:
        return "The keys could not be sent. " + (err or "").strip()
    return "Pressed " + (keys or "").strip() + "."


def scroll(direction: str, times: int = 3) -> str:
    """Scroll the window that has focus, up or down."""
    problem = _needs_windows()
    if problem:
        return problem
    way = (direction or "").strip().lower()
    if way not in ("up", "down"):
        return "Say scroll up or scroll down."
    try:
        code, _out, err = _ps(SCROLL_SCRIPT, timeout=20, direction=way,
                              steps=str(max(1, min(30, int(times)))))
    except Exception as exc:
        return "The window could not be scrolled: " + str(exc)
    if code != 0:
        return "The window could not be scrolled. " + (err or "").strip()
    return "Scrolled " + way + "."


def activate(title: str) -> str:
    """Bring the window whose name contains *title* to the front."""
    problem = _needs_windows()
    if problem:
        return problem
    wanted = (title or "").strip()
    if not wanted:
        return "Which window should I switch to?"
    try:
        code, out, err = _ps(ACTIVATE_SCRIPT, timeout=20, target=wanted)
    except Exception as exc:
        return "The window could not be found: " + str(exc)
    if code != 0:
        return "The window could not be found. " + (err or "").strip()
    answer = (out or "").strip()
    if answer == "NOTFOUND":
        return "No window called " + wanted + " is open."
    if answer.startswith("OK|"):
        return "Switched to " + answer.split("|", 1)[1] + "."
    return "No window called " + wanted + " is open."


def brightness(direction: str, steps: int = 10) -> str:
    """Turn the screen brightness up or down, in steps of ten."""
    problem = _needs_windows()
    if problem:
        return problem
    way = (direction or "").strip().lower()
    if way not in ("up", "down"):
        return "Say brightness up or brightness down."
    try:
        code, out, err = _ps(
            "AIO_STEPS=1;" + BRIGHTNESS_SCRIPT.replace(
                "$target = [int]$env:AIO_TARGET",
                "$now = (Get-CimInstance -Namespace root/wmi -ClassName WmiMonitorBrightness).CurrentBrightness;"
                "$target = if ($env:AIO_TARGET -eq 'up') { $now + " + str(int(steps)) + " } else { $now - " + str(int(steps)) + " }"),
            timeout=30, target=way)
    except Exception as exc:
        return "The brightness could not be changed: " + str(exc)
    if code != 0:
        return ("The brightness could not be changed. " + (err or "").strip()
                + " Some screens, and most desktop monitors, cannot be dimmed this way.")
    answer = (out or "").strip()
    if answer.startswith("OK|"):
        parts = answer.split("|")
        if len(parts) >= 3:
            return "Brightness was " + parts[1] + " and is now " + parts[2] + "."
    return "Brightness " + way + "."


def wifi(on: bool) -> str:
    """Switch the wireless adapter on or off."""
    problem = _needs_windows()
    if problem:
        return problem
    try:
        code, out, err = _ps(WIFI_SCRIPT, timeout=40, target="on" if on else "off")
    except Exception as exc:
        return "The wireless adapter could not be changed: " + str(exc)
    answer = (out or "").strip()
    if answer == "NONE":
        return "There is no wireless adapter on this machine."
    if code != 0:
        return ("The wireless adapter could not be changed. " + (err or "").strip()
                + " This usually needs the assistant to be run as administrator.")
    return "Wi-Fi is " + ("on" if on else "off") + "."


def describe() -> str:
    """One line about what can be driven here, for `doctor`."""
    if available():
        return ("The screen can be driven: numbered controls, clicking by name or number, "
                "keys, scrolling, windows, brightness and Wi-Fi.")
    return "Driving the screen needs Windows, and this is not Windows."
