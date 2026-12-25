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
import pathlib
import time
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
#: AIO_LOCATE=1 finds it and reports where it is without invoking it, which is
#: what a right click and a double click need: a context menu is not an invoke,
#: and a double click is two real clicks at the control.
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
if ($env:AIO_LOCATE -ne '1') {
  try {
    $pattern = $best.GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern)
    $pattern.Invoke()
    $invoked = $true
  } catch { $invoked = $false }
}
if ($invoked) { [Console]::Out.Write("INVOKED|" + $best.Current.Name); exit 0 }
$box = $best.Current.BoundingRectangle
if ($box.IsEmpty) { [Console]::Out.Write("NOTHING"); exit 0 }
$x = [int]($box.X + $box.Width / 2)
$y = [int]($box.Y + $box.Height / 2)
[Console]::Out.Write("AT|" + $x + "|" + $y + "|" + $best.Current.Name)
"""

#: A click at a point, through the same messages the mouse sends.
#: AIO_BUTTON is left, right or middle; AIO_COUNT is how many clicks in a row,
#: which is how a double click is made: two down-and-up pairs, 40 ms apart.
CLICK_SCRIPT = r"""
$signature = '[DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);' +
             '[DllImport("user32.dll")] public static extern void mouse_event(uint flags, uint dx, uint dy, uint data, int extra);'
$mouse = Add-Type -MemberDefinition $signature -Name 'Mouse' -Namespace 'Win32' -PassThru
$button = $env:AIO_BUTTON
if ([string]::IsNullOrWhiteSpace($button)) { $button = 'left' }
switch ($button) {
  'right'  { $down = 0x0008; $up = 0x0010 }
  'middle' { $down = 0x0020; $up = 0x0040 }
  default  { $down = 0x0002; $up = 0x0004 }
}
$count = 1
if (-not [string]::IsNullOrWhiteSpace($env:AIO_COUNT)) { $count = [int]$env:AIO_COUNT }
if ($count -lt 1) { $count = 1 }
$null = $mouse::SetCursorPos([int]$env:AIO_X, [int]$env:AIO_Y)
Start-Sleep -Milliseconds 60
for ($i = 0; $i -lt $count; $i++) {
  $mouse::mouse_event($down, 0, 0, 0, 0)
  $mouse::mouse_event($up, 0, 0, 0, 0)
  if ($i -lt $count - 1) { Start-Sleep -Milliseconds 40 }
}
"""

#: Keys, sent to whatever window has focus, in the order they were asked for.
KEYS_SCRIPT = r"""
Add-Type -AssemblyName System.Windows.Forms
$count = 1
if (-not [string]::IsNullOrWhiteSpace($env:AIO_TIMES)) { $count = [int]$env:AIO_TIMES }
if ($count -lt 1) { $count = 1 }
for ($i = 0; $i -lt $count; $i++) {
  [System.Windows.Forms.SendKeys]::SendWait($env:AIO_KEYS)
  if ($i -lt $count - 1) { Start-Sleep -Milliseconds 60 }
}
"""

#: The Windows key itself, which SendKeys cannot send: its "win" is Control
#: Escape, which opens the Start menu and is not the same thing at all. Every
#: shortcut that needs the real Windows key goes through here, with the key held
#: down and let go around one other key.
WIN_KEY_SCRIPT = r"""
$signature = '[DllImport("user32.dll")] public static extern void keybd_event(byte key, byte scan, uint flags, int extra);'
$keys = Add-Type -MemberDefinition $signature -Name 'Keys' -Namespace 'Win32' -PassThru
$windows = 0x5B
$other = [byte]$env:AIO_VK
$keys::keybd_event($windows, 0, 0, 0)
Start-Sleep -Milliseconds 60
$keys::keybd_event($other, 0, 0, 0)
Start-Sleep -Milliseconds 60
$keys::keybd_event($other, 0, 2, 0)
$keys::keybd_event($windows, 0, 2, 0)
"""

#: The virtual key code of each key that is used with the Windows key.
WIN_KEY_CODES = {
    "d": 0x44, "e": 0x45, "i": 0x49, "l": 0x4C, "m": 0x4D,
    "tab": 0x09, "left": 0x25, "up": 0x26, "right": 0x27, "down": 0x28,
    "home": 0x24,
}

#: The media keys, which are not on any keyboard a person can press and have no
#: SendKeys name. One key code, pressed and released.
MEDIA_SCRIPT = r"""
$signature = '[DllImport("user32.dll")] public static extern void keybd_event(byte key, byte scan, uint flags, int extra);'
$keys = Add-Type -MemberDefinition $signature -Name 'Media' -Namespace 'Win32' -PassThru
$code = [byte]$env:AIO_VK
$keys::keybd_event($code, 0, 0, 0)
Start-Sleep -Milliseconds 60
$keys::keybd_event($code, 0, 2, 0)
"""

#: What each media word does, as a virtual key code.
MEDIA_KEY_CODES = {
    "play": 0xB3, "pause": 0xB3, "play pause": 0xB3, "resume": 0xB3,
    "next": 0xB0, "next track": 0xB0, "skip": 0xB0,
    "previous": 0xB1, "previous track": 0xB1, "last track": 0xB1,
    "stop": 0xB2,
}

#: Reads the window that has focus: its title, then the name of every control
#: on it, in the order they appear. This is Windows' own accessibility layer,
#: the same one a screen reader uses, so a program that is usable by a screen
#: reader can be read out here too.
READ_WINDOW_SCRIPT = r"""
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
$root = [System.Windows.Automation.AutomationElement]::FocusedElement
if ($root -eq $null) { exit 1 }
$walker = [System.Windows.Automation.TreeWalker]::ControlViewWalker
$top = $root
$guard = 0
while ($top -ne $null -and $guard -lt 40) {
  if ($top.Current.ControlType -eq [System.Windows.Automation.ControlType]::Window) { break }
  $top = $walker.GetParent($top)
  $guard = $guard + 1
}
if ($top -eq $null) { $top = $root }
[Console]::Out.WriteLine("TITLE:" + $top.Current.Name)
$limit = [int]$env:AIO_LIMIT
if ($limit -lt 1) { $limit = 60 }
$found = 0
$node = $walker.GetFirstChild($top)
while ($node -ne $null -and $found -lt $limit) {
  $name = $node.Current.Name
  $kind = $node.Current.ControlType.ProgrammaticName
  if (-not [string]::IsNullOrWhiteSpace($name)) {
    [Console]::Out.WriteLine($kind + ":" + $name)
    $found = $found + 1
  }
  $child = $walker.GetFirstChild($node)
  while ($child -ne $null -and $found -lt $limit) {
    $childName = $child.Current.Name
    if (-not [string]::IsNullOrWhiteSpace($childName)) {
      [Console]::Out.WriteLine($child.Current.ControlType.ProgrammaticName + ":" + $childName)
      $found = $found + 1
    }
    $child = $walker.GetNextSibling($child)
  }
  $node = $walker.GetNextSibling($node)
}
"""

#: The window that has focus, as a picture, for showing to someone who can see.
SCREENSHOT_SCRIPT = r"""
$signature = '[DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();' +
             '[DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr handle, out RECT rect);' +
             '[StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left; public int Top; public int Right; public int Bottom; }'
$window = Add-Type -MemberDefinition $signature -Name 'Shot' -Namespace 'Win32' -PassThru
Add-Type -AssemblyName System.Drawing
Add-Type -AssemblyName System.Windows.Forms
$whole = $env:AIO_WHOLE -eq '1'
if ($whole) {
  $bounds = [System.Windows.Forms.SystemInformation]::VirtualScreen
  $x = $bounds.X; $y = $bounds.Y; $width = $bounds.Width; $height = $bounds.Height
} else {
  $rect = New-Object Win32.Shot+RECT
  $null = $window::GetWindowRect($window::GetForegroundWindow(), [ref]$rect)
  $x = $rect.Left; $y = $rect.Top
  $width = $rect.Right - $rect.Left; $height = $rect.Bottom - $rect.Top
}
if ($width -le 0 -or $height -le 0) { exit 1 }
$bitmap = New-Object System.Drawing.Bitmap $width, $height
$graphics = [System.Drawing.Graphics]::FromImage($bitmap)
$graphics.CopyFromScreen($x, $y, 0, 0, (New-Object System.Drawing.Size $width, $height))
$bitmap.Save($env:AIO_PATH, [System.Drawing.Imaging.ImageFormat]::Png)
$graphics.Dispose()
$bitmap.Dispose()
"""

#: The title of the window that has focus, so a command can name what it acts on.
FOREGROUND_SCRIPT = r"""
$signature = '[DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();' +
             '[DllImport("user32.dll")] public static extern int GetWindowText(IntPtr handle, System.Text.StringBuilder text, int count);'
$window = Add-Type -MemberDefinition $signature -Name 'Front' -Namespace 'Win32' -PassThru
$text = New-Object System.Text.StringBuilder 512
$null = $window::GetWindowText($window::GetForegroundWindow(), $text, 512)
[Console]::Out.Write($text.ToString())
"""

#: The mouse wheel, in the window that has focus. Up and down are the vertical
#: wheel; left and right are the horizontal one, which is the same call with the
#: other flag, so a wide page or a spreadsheet can be scrolled sideways.
SCROLL_SCRIPT = r"""
$signature = '[DllImport("user32.dll")] public static extern void mouse_event(uint flags, uint dx, uint dy, uint data, int extra);'
$mouse = Add-Type -MemberDefinition $signature -Name 'Wheel' -Namespace 'Win32' -PassThru
$steps = [int]$env:AIO_STEPS
$way = $env:AIO_DIRECTION
$forward = ($way -eq 'up') -or ($way -eq 'right')
$flag = 0x0800
if (($way -eq 'left') -or ($way -eq 'right')) { $flag = 0x1000 }
for ($i = 0; $i -lt $steps; $i++) {
  if ($forward) { $mouse::mouse_event($flag, 0, 0, 120, 0) } else { $mouse::mouse_event($flag, 0, 0, -120, 0) }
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


#: What a click is called, in the words the person hears back.
def click_verb(button: str = "left", count: int = 1) -> str:
    if (button or "left").lower() == "right":
        return "Right-clicked"
    if (button or "left").lower() == "middle":
        return "Middle-clicked"
    return "Double-clicked" if int(count) > 1 else "Clicked"


def click_point(x: int, y: int, button: str = "left", count: int = 1) -> str:
    """Click at a point: once, twice, or with the right button.

    For a control that was listed a moment ago, and for the click that opens an
    item (twice) or its menu (right button).
    """
    problem = _needs_windows()
    if problem:
        return problem
    try:
        code, _out, err = _ps(CLICK_SCRIPT, timeout=20, x=str(int(x)), y=str(int(y)),
                              button=(button or "left"), count=str(max(1, int(count))))
    except Exception as exc:
        return "The click could not be sent: " + str(exc)
    if code != 0:
        return "The click could not be sent. " + (err or "").strip()
    return ""


def click_number(number: int, button: str = "left", count: int = 1) -> str:
    """Click control number *number* from the last list that was read out."""
    if not _LAST:
        return "There are no numbers on screen yet. Say show numbers first."
    for control in _LAST:
        if control.number == int(number):
            problem = click_point(control.x, control.y, button=button, count=count)
            if problem:
                return problem
            return click_verb(button, count) + " " + control.name + "."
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


def click_name(name: str, button: str = "left", count: int = 1) -> str:
    """Click the control whose name is *name*, or the closest name containing it.

    A plain left click lets Windows invoke the control, which is the surest way
    to press a button. A double click or a right click cannot: a context menu is
    not an invoke, and opening an item means two real clicks on it, so those
    find where it is and click there.
    """
    problem = _needs_windows()
    if problem:
        return problem
    wanted = (name or "").strip()
    if not wanted:
        return "Which control should I click?"
    locate = "1" if ((button or "left").lower() != "left" or int(count) > 1) else ""
    try:
        code, out, err = _ps(FIND_SCRIPT, timeout=30, target=wanted, locate=locate)
    except Exception as exc:
        return "The control could not be looked for: " + str(exc)
    if code != 0:
        return "The control could not be looked for. " + (err or "").strip()
    answer = (out or "").strip()
    if answer == "NOTFOUND" or answer == "NOTHING":
        return ("I could not find anything called " + wanted + " on screen. Say show numbers "
                "to hear what is there.")
    if answer.startswith("INVOKED|"):
        return click_verb(button, count) + " " + answer.split("|", 1)[1] + "."
    if answer.startswith("AT|"):
        parts = answer.split("|")
        if len(parts) >= 4:
            problem = click_point(int(parts[1]), int(parts[2]), button=button, count=count)
            if problem:
                return problem
            return click_verb(button, count) + " " + parts[3] + "."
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


def press(keys: str, times: int = 1) -> str:
    """Send keys to the window that has focus, once or a number of times."""
    problem = _needs_windows()
    if problem:
        return problem
    sequence = to_sendkeys(keys)
    if not sequence:
        return "Which keys should I press?"
    count = max(1, min(50, int(times or 1)))
    try:
        code, _out, err = _ps(KEYS_SCRIPT, timeout=20, keys=sequence, times=str(count))
    except Exception as exc:
        return "The keys could not be sent: " + str(exc)
    if code != 0:
        return "The keys could not be sent. " + (err or "").strip()
    said = "Pressed " + (keys or "").strip()
    if count > 1:
        said += " " + str(count) + " times"
    return said + "."


def win_key(key: str) -> str:
    """One key with the real Windows key held down, such as Windows and Left."""
    problem = _needs_windows()
    if problem:
        return problem
    name = (key or "").strip().lower()
    code = WIN_KEY_CODES.get(name)
    if code is None:
        return "I do not know the Windows key combination for " + (name or "that") + "."
    try:
        status, _out, err = _ps(WIN_KEY_SCRIPT, timeout=20, vk=str(code))
    except Exception as exc:
        return "The keys could not be sent: " + str(exc)
    if status != 0:
        return "The keys could not be sent. " + (err or "").strip()
    return ""


def media(action: str) -> str:
    """Play, pause, or skip: the keys on a keyboard that are not keys."""
    problem = _needs_windows()
    if problem:
        return problem
    name = " ".join((action or "").split()).strip().lower()
    code = MEDIA_KEY_CODES.get(name)
    if code is None:
        return "Say media play, media pause, media next or media previous."
    try:
        status, _out, err = _ps(MEDIA_SCRIPT, timeout=20, vk=str(code))
    except Exception as exc:
        return "The media key could not be sent: " + str(exc)
    if status != 0:
        return "The media key could not be sent. " + (err or "").strip()
    return "Done."


def read_window(limit: int = 60) -> Tuple[str, List[str], str]:
    """(title, the names on the window, an error). Nothing is changed by reading."""
    problem = _needs_windows()
    if problem:
        return "", [], problem
    try:
        status, out, err = _ps(READ_WINDOW_SCRIPT, timeout=25, limit=str(max(1, limit)))
    except Exception as exc:
        return "", [], "The window could not be read: " + str(exc)
    if status != 0:
        return "", [], "The window could not be read. " + (err or "").strip()
    title = ""
    names: List[str] = []
    for line in (out or "").splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith("TITLE:"):
            title = line[len("TITLE:"):].strip()
            continue
        kind, _sep, name = line.partition(":")
        said = " ".join(name.split())
        if said:
            names.append(_readable_kind(kind) + said)
    return title, names, ""


#: The control kinds, said the way a person would say them.
CONTROL_WORDS = {
    "ControlType.Button": "button ",
    "ControlType.Edit": "text field ",
    "ControlType.Text": "",
    "ControlType.MenuItem": "menu item ",
    "ControlType.Menu": "menu ",
    "ControlType.List": "list ",
    "ControlType.ListItem": "item ",
    "ControlType.ComboBox": "list of choices ",
    "ControlType.CheckBox": "tick box ",
    "ControlType.RadioButton": "choice ",
    "ControlType.Tab": "tab strip ",
    "ControlType.TabItem": "tab ",
    "ControlType.Tree": "tree ",
    "ControlType.TreeItem": "tree item ",
    "ControlType.Hyperlink": "link ",
    "ControlType.Document": "document ",
    "ControlType.ToolBar": "toolbar ",
    "ControlType.Pane": "",
    "ControlType.Custom": "",
    "ControlType.Window": "",
}


def _readable_kind(kind: str) -> str:
    """The control kind as a word he can use, or nothing for plain text."""
    return CONTROL_WORDS.get((kind or "").strip(), "")


def screenshot(whole_screen: bool = False) -> str:
    """Save a picture of the window in front, or of the whole screen."""
    problem = _needs_windows()
    if problem:
        return problem
    folder = pathlib.Path(os.path.expanduser("~")) / "Pictures" / "Assistant screenshots"
    try:
        folder.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        return "The picture could not be saved: " + str(exc)
    stamp = time.strftime("%Y-%m-%d %H-%M-%S")
    target = folder / ("screen " + stamp + ".png" if whole_screen
                       else "window " + stamp + ".png")
    try:
        status, _out, err = _ps(SCREENSHOT_SCRIPT, timeout=25, path=str(target),
                                whole="1" if whole_screen else "0")
    except Exception as exc:
        return "The picture could not be taken: " + str(exc)
    if status != 0 or not target.exists():
        return "The picture could not be taken. " + (err or "").strip()
    return str(target)


def foreground_title() -> str:
    """The title of the window that has focus, or "" when it cannot be read."""
    if not winutil.is_windows():
        return ""
    try:
        code, out, _err = _ps(FOREGROUND_SCRIPT, timeout=15)
    except Exception:
        return ""
    if code != 0:
        return ""
    return " ".join((out or "").split()).strip()


def scroll(direction: str, times: int = 3) -> str:
    """Scroll the window that has focus: up, down, left or right."""
    problem = _needs_windows()
    if problem:
        return problem
    way = (direction or "").strip().lower()
    if way not in ("up", "down", "left", "right"):
        return "Say scroll up, scroll down, scroll left or scroll right."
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
