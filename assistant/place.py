"""Where the person is, so the weather names his own district.

Asking the weather service with no place at all is what made the answer wrong:
an empty place means the service geolocates the request by its address, which
is the town the network is in and not the town the person lives in. A place is
worked out here instead, and the answer says which place it used.

Four answers, in the order they are tried:

* the place he named in the command, which is used and nothing more is said;
* the place Windows says this computer is, when location is switched on for
  desktop programs, which is the only one that follows him when he travels;
* the place he saved once, which starts as the town this copy came with so the
  first answer already names the right district;
* and only when there is none of those, a guess from the network, which is
  said out loud as a guess, because a network's city is not where a person
  lives.

Nothing here falls back silently. A place that came from a fallback is named in
the answer, and the answer says what to say to change it.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable, Optional, Tuple

from . import winutil

#: The setting the place is kept in. Empty means the place this copy came with.
PLACE_KEY = "home_place"

#: The place this copy starts with, so the first weather answer is already the
#: right district rather than the network's town. One sentence changes it.
DEFAULT_PLACE = "Baripada, Mayurbhanj, Odisha"

#: How long Windows is given to answer where the computer is.
LOCATE_TIMEOUT = 6.0

#: The PowerShell that asks Windows for the computer's position, and prints it
#: as latitude,longitude. It prints nothing when location is switched off for
#: desktop programs, which is the usual case, and that is not an error: it just
#: means the saved place is used instead.
LOCATE_SCRIPT = r"""
$ErrorActionPreference = 'Stop'
try {
  Add-Type -AssemblyName System.Runtime.WindowsRuntime | Out-Null
  $null = [Windows.Devices.Geolocation.Geolocator, Windows.Devices.Geolocation, ContentType=WindowsRuntime]
  $locator = New-Object Windows.Devices.Geolocation.Geolocator
  $op = $locator.GetGeopositionAsync()
  $asTask = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
      $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and
      $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
  $task = $asTask.MakeGenericMethod([Windows.Devices.Geolocation.Geoposition]).Invoke($null, @($op))
  if (-not $task.Wait(TIMEOUT_MS)) { exit 1 }
  $position = $task.Result.Coordinate.Point.Position
  [Console]::Out.Write($position.Latitude.ToString() + "," + $position.Longitude.ToString())
} catch { exit 1 }
"""


def pretty(text: str) -> str:
    """A place written the way it is written on a map, for showing back to him.

    What he says is stored as he said it, because a name he chose is his; this
    only tidies the sentence that repeats it, since a spoken name arrives in
    lower case.
    """
    words = []
    for word in (text or "").split():
        words.append(word[:1].upper() + word[1:] if word.islower() else word)
    return " ".join(words)


@dataclass(frozen=True)
class Where:
    """One answer to "where is he": what to ask the service, and what to call it."""

    query: str
    name: str
    source: str
    latitude: float = 0.0
    longitude: float = 0.0

    @property
    def known(self) -> bool:
        return bool(self.query)


def saved(config) -> str:
    """The place he saved, or the place this copy came with."""
    try:
        kept = str(config.get(PLACE_KEY) or "").strip()
    except Exception:
        kept = ""
    return kept or DEFAULT_PLACE


def is_the_default(config) -> bool:
    """Whether the place in use is the one this copy came with."""
    try:
        return not str(config.get(PLACE_KEY) or "").strip()
    except Exception:
        return True


def remember(config, text: str) -> str:
    """Save a place, and say so in the words he will hear."""
    wanted = " ".join((text or "").split()).strip(" .,")
    if not wanted:
        return "Which place? For example: place Baripada."
    try:
        config.set(PLACE_KEY, wanted)
        config.save()
    except Exception as exc:
        return "The place could not be saved: " + str(exc) + ". The weather keeps using " + saved(config) + "."
    return "Your place is now " + pretty(wanted) + "."


def coordinates_from_windows(timeout: float = LOCATE_TIMEOUT) -> Optional[Tuple[float, float]]:
    """Where Windows says this computer is, or None when it will not say.

    None is the normal answer: Windows only gives a desktop program its position
    when location is switched on for desktop programs, and on a computer that
    does not travel it is usually off. Nothing is guessed here.
    """
    if not winutil.is_windows():
        return None
    script = LOCATE_SCRIPT.replace("TIMEOUT_MS", str(int(max(1.0, timeout) * 1000)))
    try:
        code, out, _err = winutil.run_powershell(script, timeout=timeout + 10)
    except Exception:
        return None
    if code != 0:
        return None
    return parse_coordinates(out)


def parse_coordinates(text: str) -> Optional[Tuple[float, float]]:
    """latitude,longitude from the PowerShell answer, or None when it is not that."""
    found = re.match(r"^\s*(-?\d+(?:\.\d+)?)\s*,\s*(-?\d+(?:\.\d+)?)\s*$", text or "")
    if not found:
        return None
    latitude, longitude = float(found.group(1)), float(found.group(2))
    if not (-90.0 <= latitude <= 90.0 and -180.0 <= longitude <= 180.0):
        return None
    if latitude == 0.0 and longitude == 0.0:
        # The Gulf of Guinea is what a broken fix reports, never a real person.
        return None
    return latitude, longitude


def locate(config, asked: str = "",
           finder: Optional[Callable[[], Optional[Tuple[float, float]]]] = None) -> Where:
    """Work out which place to use, and where that answer came from."""
    named = " ".join((asked or "").split()).strip()
    if named:
        return Where(named, named, "asked")
    look = finder or coordinates_from_windows
    try:
        found = look()
    except Exception:
        found = None
    if found:
        latitude, longitude = found
        # The service is asked by coordinates and answers with the place itself,
        # so the name in the sentence is the service's own, not one we invented.
        return Where(str(latitude) + "," + str(longitude), "", "system", latitude, longitude)
    kept = saved(config)
    if kept:
        source = "default" if is_the_default(config) else "saved"
        return Where(kept, kept, source)
    return Where("", "", "network")


def note_for(where: Where) -> str:
    """What the weather sentence must add about where the place came from.

    Empty for a place he named and for the place Windows gave, because both are
    where he actually is. Empty for the saved place too: the sentence names it,
    which is the whole disclosure. Only a network guess is spoken as a guess.
    """
    if where.source == "network":
        return (" That place is a guess from your network, not your own. Say \"my place is "
                + DEFAULT_PLACE.split(",")[0] + "\" once and I will use that instead.")
    return ""


def describe_choice(config, where: Optional[Where] = None) -> str:
    """What the place command says: which place is in use, and how it was chosen."""
    chosen = where or locate(config)
    if chosen.source == "system":
        return ("Windows says this computer is at " + str(round(chosen.latitude, 3)) + ", "
                + str(round(chosen.longitude, 3)) + ", so the weather uses that.")
    if chosen.source == "default":
        return ("Your place is " + pretty(chosen.name) + ", the one this copy came with. Say "
                "\"my place is \" and your town to change it.")
    if chosen.source == "saved":
        return "Your place is " + pretty(chosen.name) + "."
    if chosen.source == "asked":
        return "The weather would use " + chosen.name + "."
    return ("I do not know your place yet, so the weather would guess it from your network. "
            "Say \"my place is \" and your town once, and I will use that.")
