"""Time, battery, disk space, network address, volume and power."""
from __future__ import annotations

import os
import shutil
from datetime import datetime
from pathlib import Path

from .. import winutil
from ..registry import registry
from ..result import fail, ok


def _gb(value: float) -> str:
    return str(round(value / (1024 ** 3), 1)) + " gigabytes"


@registry.command(
    "time",
    "Reads out the date and the time.",
    "time",
    category="system",
    aliases=("date", "samay"),
)
def cmd_time(ctx, args):
    now = datetime.now()
    spoken = now.strftime("%A, %d %B %Y, %I:%M %p")
    return ok(now.strftime("%A %d %B %Y, %H:%M") + "\n" + spoken.replace(" 0", " "))


@registry.command(
    "today",
    "Reads out today's date and day of the week.",
    "today",
    category="system",
    aliases=("weekday", "aaj"),
)
def cmd_today(ctx, args):
    now = datetime.now()
    return ok(
        "Today is "
        + now.strftime("%A")
        + ", "
        + now.strftime("%d %B %Y")
        + ". That is day "
        + str(now.timetuple().tm_yday)
        + " of the year."
    )


def battery_state():
    """(percent, plugged in or None) or (None, None) when unknown."""
    if winutil.have_module("psutil"):
        try:
            import psutil  # type: ignore

            info = psutil.sensors_battery()
            if info is not None:
                return int(info.percent), bool(info.power_plugged)
        except Exception:
            pass
    if winutil.is_windows():
        code, out, _err = winutil.run_powershell(
            "Get-CimInstance -ClassName Win32_Battery | Select-Object -ExpandProperty EstimatedChargeRemaining"
        )
        if code == 0 and out.strip().isdigit():
            return int(out.strip()), None
    for entry in Path("/sys/class/power_supply").glob("BAT*") if os.path.isdir("/sys/class/power_supply") else []:
        try:
            return int((entry / "capacity").read_text().strip()), None
        except (OSError, ValueError):
            continue
    return None, None


@registry.command(
    "battery",
    "Reads out the battery level.",
    "battery",
    category="system",
    aliases=("charge",),
)
def cmd_battery(ctx, args):
    percent, plugged = battery_state()
    if percent is None:
        return fail("The battery level could not be read on this machine. On Windows this needs PowerShell, which every Windows machine has.")
    message = "The battery is at " + str(percent) + " percent"
    if plugged is True:
        message += " and the charger is connected"
    elif plugged is False:
        message += " and the charger is not connected"
    return ok(message + ".")


@registry.command(
    "disk",
    "Shows how much space is free on the drive that holds your files.",
    "disk",
    category="system",
    aliases=("storage", "space"),
)
def cmd_disk(ctx, args):
    home = str(Path.home())
    try:
        usage = shutil.disk_usage(home)
    except OSError as exc:
        return fail("The disk could not be read: " + str(exc))
    return ok(
        "The drive holding your files has "
        + _gb(usage.free)
        + " free of "
        + _gb(usage.total)
        + " in total."
    )


@registry.command(
    "ip",
    "Shows this computer's address on the local network.",
    "ip",
    category="system",
    aliases=("ipaddress",),
)
def cmd_ip(ctx, args):
    address = winutil.local_ip()
    if not address:
        return fail("The network address could not be read. The computer may not be on a network.")
    return ok("This computer's local network address is " + address + ".")


@registry.command(
    "volume",
    "Turns the sound up, down or off, a few steps at a time.",
    "volume [up | down | mute]",
    category="system",
    aliases=("sound", "awaaz"),
)
def cmd_volume(ctx, args):
    action = (args[0].lower() if args else "").strip()
    if action not in {"up", "down", "mute"}:
        return fail("Say volume up, volume down, or volume mute.")
    steps = 2
    if len(args) > 1 and args[1].isdigit():
        steps = max(1, min(20, int(args[1])))
    if not winutil.is_windows():
        return fail("Changing the volume needs Windows. On other systems use the keyboard volume keys.")
    keys = {"up": 0xAF, "down": 0xAE, "mute": 0xAD}
    presses = 1 if action == "mute" else steps
    script = (
        "$signature = '[DllImport(\"user32.dll\")] public static extern void keybd_event(byte key, byte scan, uint flags, int extra);';"
        "$keys = Add-Type -MemberDefinition $signature -Name 'Keys' -Namespace 'Win32' -PassThru;"
        "1.." + str(presses) + " | ForEach-Object {"
        " $keys::keybd_event(" + str(keys[action]) + ", 0, 0, 0);"
        " $keys::keybd_event(" + str(keys[action]) + ", 0, 2, 0);"
        " Start-Sleep -Milliseconds 80 };"
    )
    code, _out, err = winutil.run_powershell(script, timeout=30)
    if code != 0:
        return fail("The volume keys could not be sent. " + (err or ""))
    if action == "mute":
        return ok("Mute toggled.")
    return ok("Volume " + action + ", " + str(steps) + " steps.")


def _power_allowed(ctx):
    if not ctx.config.get("allow_power_actions"):
        return (
            "That is turned off by default, so nothing happened. "
            "To allow it, run: settings set allow_power_actions yes, then try again."
        )
    if not winutil.is_windows():
        return "Power commands need Windows. Nothing happened."
    return None


#: What the phone says instead of asking. An app cannot power a phone off, and a
#: refusal must sound like a decision, never like something that went wrong.
PHONE_REFUSALS = {
    "shutdown": "Shutting down is not something this phone can do. Nothing was changed.",
    "restart": "Restarting is not something this phone can do. Nothing was changed.",
    "lock": "Locking the screen is not something this phone can do. Nothing was changed.",
}


def _on_phone() -> bool:
    """True in the Android app, where these four have nothing to act on."""
    from .. import updates

    return updates.is_android()


@registry.command(
    "shutdown",
    "Shuts the computer down, after a typed confirmation. Off by default.",
    "shutdown",
    category="power",
    danger=True,
    aliases=("poweroff",),
)
def cmd_shutdown(ctx, args):
    if _on_phone():
        return fail(PHONE_REFUSALS["shutdown"])
    problem = _power_allowed(ctx)
    if problem:
        return fail(problem)
    if not ctx.typed_confirm("SHUTDOWN", "This shuts the computer down immediately and closes every program."):
        return ok("Cancelled. Nothing was changed.")
    worked, message = winutil.start_process(["shutdown", "/s", "/t", "0"])
    return ok("Shutting down now.") if worked else fail(message)


@registry.command(
    "restart",
    "Restarts the computer, after a typed confirmation. Off by default.",
    "restart",
    category="power",
    danger=True,
    aliases=("reboot",),
)
def cmd_restart(ctx, args):
    if _on_phone():
        return fail(PHONE_REFUSALS["restart"])
    problem = _power_allowed(ctx)
    if problem:
        return fail(problem)
    if not ctx.typed_confirm("RESTART", "This restarts the computer immediately and closes every program."):
        return ok("Cancelled. Nothing was changed.")
    worked, message = winutil.start_process(["shutdown", "/r", "/t", "0"])
    return ok("Restarting now.") if worked else fail(message)


@registry.command(
    "lock",
    "Locks the screen. Off by default.",
    "lock",
    category="power",
    danger=True,
    aliases=("lockpc",),
)
def cmd_lock(ctx, args):
    if _on_phone():
        return fail(PHONE_REFUSALS["lock"])
    problem = _power_allowed(ctx)
    if problem:
        return fail(problem)
    if not ctx.typed_confirm("LOCK", "This locks the computer. You will need your password or PIN to come back."):
        return ok("Cancelled. Nothing was changed.")
    worked, message = winutil.start_process(["rundll32.exe", "user32.dll,LockWorkStation"])
    return ok("Locking the computer now.") if worked else fail(message)
