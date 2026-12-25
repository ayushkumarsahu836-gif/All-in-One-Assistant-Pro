"""The weather, in one short sentence, with no key needed.

wttr.in answers a plain request with the current conditions for a place, so
there is nothing to sign up for and nothing to configure. When it cannot be
reached the answer says so in plain words and nothing else happens.
"""
from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Callable, Optional

BASE = "https://wttr.in/"
TIMEOUT = 8


class WeatherError(Exception):
    """The weather could not be read. The message is written for the person."""


def fetch_json(url: str, timeout: float = TIMEOUT) -> Any:
    request = urllib.request.Request(url, headers={"User-Agent": "curl/8"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as reply:
            return json.loads(reply.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as exc:
        raise WeatherError("the weather service answered with code " + str(exc.code)) from None
    except (urllib.error.URLError, OSError):
        raise WeatherError("the network could not be reached") from None
    except ValueError:
        raise WeatherError("the weather service sent something that could not be read") from None


def _first(value: Any) -> str:
    """wttr.in wraps many fields in a one-item list of dicts."""
    if isinstance(value, list) and value:
        item = value[0]
        if isinstance(item, dict):
            for key in ("value", "areaName"):
                if key in item:
                    return str(item[key])
            return ""
    return str(value or "")


def _cannot(cause: str, place: str) -> "WeatherError":
    """The failure, in words he can act on rather than only what went wrong."""
    advice = (" Check the connection and try again."
              if "network" in cause else " Try again in a moment.")
    if not place:
        advice += (" Saying a city's name can help too, for example: weather Bhubaneswar.")
    return WeatherError("I could not read the weather: " + cause + "." + advice)


def describe(city: str, fetch: Optional[Callable[[str], Any]] = None) -> str:
    """One sentence about the weather in that place."""
    place = (city or "").strip()
    url = BASE + urllib.parse.quote(place.replace(" ", "+") if place else "") + "?format=j1"
    reader = fetch or fetch_json
    try:
        data = reader(url)
    except WeatherError as exc:
        raise _cannot(str(exc), place) from None
    except Exception as exc:  # a reader that fails in its own way
        raise _cannot(str(exc), place) from None
    if not isinstance(data, dict):
        raise _cannot("the weather service sent something that could not be read", place)
    conditions = data.get("current_condition") or []
    if not conditions:
        raise _cannot("the weather service did not send the current conditions", place)
    now = conditions[0]
    area = data.get("nearest_area") or []
    named = ""
    if area and isinstance(area[0], dict):
        named = _first(area[0].get("areaName"))
    where = named or place or "here"
    temperature = str(now.get("temp_C") or "").strip()
    feels = str(now.get("FeelsLikeC") or "").strip()
    humidity = str(now.get("humidity") or "").strip()
    wind = str(now.get("windspeedKmph") or "").strip()
    sky = _first(now.get("weatherDesc")).strip().lower()
    if not temperature:
        raise _cannot("the weather service did not send a temperature", place)
    said = where + ": " + temperature + " degrees"
    if sky:
        said += ", " + sky
    said += "."
    if feels and feels != temperature:
        said += " Feels like " + feels + "."
    if humidity:
        said += " Humidity " + humidity + " percent."
    if wind:
        said += " Wind " + wind + " kilometres an hour."
    return said
