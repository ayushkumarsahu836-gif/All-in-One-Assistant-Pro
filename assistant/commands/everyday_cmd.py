"""The everyday things an assistant should do and this one could not.

He said "add the commands that are missing", so this is the pass over the gap
between what the app could do and what a person speaking to it expects. Each of
these is offline unless it says otherwise, each is one short spoken answer, and
none of them changes anything on the computer.

What was missing, and why each one earns its place:

* spell - a person who cannot see the word on the screen cannot check it either.
* convert - units and temperatures, the question people ask a voice assistant.
* until - how long until a date, which the calendar cannot answer out loud.
* worldtime - the time somewhere else, which is one sentence and needs no clock.
* random - a coin, a die, or a choice between the things he lists.
* percent - the sum people do in their head and get wrong.
* slower and faster - how fast it talks, without going into the settings.
"""
from __future__ import annotations

import datetime
import random as _random
import re
from typing import Dict, List, Optional, Tuple

from ..registry import registry
from ..result import Result, fail, ok

#: The letter names said out loud. A capital is named as one, because a word
#: written in capitals is not the same word.
LETTER_NAMES = {
    "a": "ay", "b": "bee", "c": "see", "d": "dee", "e": "ee", "f": "eff",
    "g": "gee", "h": "aitch", "i": "eye", "j": "jay", "k": "kay", "l": "ell",
    "m": "em", "n": "en", "o": "oh", "p": "pee", "q": "cue", "r": "ar",
    "s": "ess", "t": "tee", "u": "you", "v": "vee", "w": "double you",
    "x": "ex", "y": "why", "z": "zed",
}

#: The units it converts, and how many of the base unit each one is. Length is in
#: metres, weight in grams, volume in litres, and time in seconds.
UNITS: Dict[str, Tuple[str, float]] = {
    # length
    "mm": ("length", 0.001), "millimetre": ("length", 0.001), "millimetres": ("length", 0.001),
    "cm": ("length", 0.01), "centimetre": ("length", 0.01), "centimetres": ("length", 0.01),
    "m": ("length", 1.0), "metre": ("length", 1.0), "metres": ("length", 1.0),
    "meter": ("length", 1.0), "meters": ("length", 1.0),
    "km": ("length", 1000.0), "kilometre": ("length", 1000.0),
    "kilometres": ("length", 1000.0), "kilometer": ("length", 1000.0),
    "kilometers": ("length", 1000.0),
    "inch": ("length", 0.0254), "inches": ("length", 0.0254), "in": ("length", 0.0254),
    "foot": ("length", 0.3048), "feet": ("length", 0.3048), "ft": ("length", 0.3048),
    "yard": ("length", 0.9144), "yards": ("length", 0.9144),
    "mile": ("length", 1609.344), "miles": ("length", 1609.344), "mi": ("length", 1609.344),
    # weight
    "mg": ("weight", 0.001), "milligram": ("weight", 0.001), "milligrams": ("weight", 0.001),
    "g": ("weight", 1.0), "gram": ("weight", 1.0), "grams": ("weight", 1.0),
    "kg": ("weight", 1000.0), "kilogram": ("weight", 1000.0),
    "kilograms": ("weight", 1000.0), "kilo": ("weight", 1000.0),
    "kilos": ("weight", 1000.0),
    "pound": ("weight", 453.59237), "pounds": ("weight", 453.59237),
    "lb": ("weight", 453.59237), "lbs": ("weight", 453.59237),
    "ounce": ("weight", 28.349523), "ounces": ("weight", 28.349523),
    "oz": ("weight", 28.349523), "stone": ("weight", 6350.29318),
    "stones": ("weight", 6350.29318),
    # volume
    "ml": ("volume", 0.001), "millilitre": ("volume", 0.001),
    "millilitres": ("volume", 0.001), "milliliter": ("volume", 0.001),
    "milliliters": ("volume", 0.001),
    "l": ("volume", 1.0), "litre": ("volume", 1.0), "litres": ("volume", 1.0),
    "liter": ("volume", 1.0), "liters": ("volume", 1.0),
    "cup": ("volume", 0.24), "cups": ("volume", 0.24),
    "pint": ("volume", 0.473176), "pints": ("volume", 0.473176),
    "gallon": ("volume", 3.785412), "gallons": ("volume", 3.785412),
    # time
    "second": ("time", 1.0), "seconds": ("time", 1.0), "sec": ("time", 1.0),
    "minute": ("time", 60.0), "minutes": ("time", 60.0), "min": ("time", 60.0),
    "hour": ("time", 3600.0), "hours": ("time", 3600.0), "hr": ("time", 3600.0),
    "day": ("time", 86400.0), "days": ("time", 86400.0),
    "week": ("time", 604800.0), "weeks": ("time", 604800.0),
}

#: The temperature scales, which are not a multiplication.
TEMPERATURES = {"c": "celsius", "celsius": "celsius", "centigrade": "celsius",
                "f": "fahrenheit", "fahrenheit": "fahrenheit",
                "k": "kelvin", "kelvin": "kelvin"}

#: The cities the world clock knows, with the timezone each one keeps. Enough to
#: answer the question people actually ask, and it says so plainly when a city is
#: not on the list rather than guessing at an offset.
CITIES: Dict[str, str] = {
    "london": "Europe/London", "paris": "Europe/Paris", "berlin": "Europe/Berlin",
    "madrid": "Europe/Madrid", "rome": "Europe/Rome", "moscow": "Europe/Moscow",
    "istanbul": "Europe/Istanbul", "dubai": "Asia/Dubai", "doha": "Asia/Qatar",
    "riyadh": "Asia/Riyadh", "tehran": "Asia/Tehran", "karachi": "Asia/Karachi",
    "delhi": "Asia/Kolkata", "new delhi": "Asia/Kolkata", "mumbai": "Asia/Kolkata",
    "kolkata": "Asia/Kolkata", "bhubaneswar": "Asia/Kolkata", "bangalore": "Asia/Kolkata",
    "bengaluru": "Asia/Kolkata", "chennai": "Asia/Kolkata", "hyderabad": "Asia/Kolkata",
    "kathmandu": "Asia/Kathmandu", "dhaka": "Asia/Dhaka", "colombo": "Asia/Colombo",
    "bangkok": "Asia/Bangkok", "singapore": "Asia/Singapore", "hong kong": "Asia/Hong_Kong",
    "beijing": "Asia/Shanghai", "shanghai": "Asia/Shanghai", "tokyo": "Asia/Tokyo",
    "seoul": "Asia/Seoul", "sydney": "Australia/Sydney", "melbourne": "Australia/Melbourne",
    "perth": "Australia/Perth", "auckland": "Pacific/Auckland",
    "new york": "America/New_York", "washington": "America/New_York",
    "boston": "America/New_York", "toronto": "America/Toronto",
    "chicago": "America/Chicago", "dallas": "America/Chicago",
    "denver": "America/Denver", "phoenix": "America/Phoenix",
    "los angeles": "America/Los_Angeles", "san francisco": "America/Los_Angeles",
    "seattle": "America/Los_Angeles", "vancouver": "America/Vancouver",
    "mexico city": "America/Mexico_City", "sao paulo": "America/Sao_Paulo",
    "buenos aires": "America/Argentina/Buenos_Aires", "lagos": "Africa/Lagos",
    "nairobi": "Africa/Nairobi", "cairo": "Africa/Cairo", "johannesburg": "Africa/Johannesburg",
    "casablanca": "Africa/Casablanca", "utc": "UTC", "gmt": "UTC",
}

#: The clock in each of those places, worked out without a timezone database.
#: Windows Python ships without one, so on a Windows machine there is nothing for
#: `zoneinfo` to read: without this table the command can only apologise, which
#: is what it did. Each entry is the standard offset from UTC in minutes and the
#: daylight rule the place follows, or None when its clock never changes. Every
#: rule here is checked against the real database for every hour of a year in
#: tests/test_everyday.py, so a wrong rule cannot ship quietly.
DAYLIGHT_EUROPE = "europe"
DAYLIGHT_UNITED_STATES = "united states"
DAYLIGHT_AUSTRALIA = "australia"
DAYLIGHT_NEW_ZEALAND = "new zealand"
DAYLIGHT_EGYPT = "egypt"

ZONE_CLOCKS: Dict[str, Tuple[int, Optional[str]]] = {
    "UTC": (0, None),
    # Europe: summer time from the last Sunday in March to the last in October.
    "Europe/London": (0, DAYLIGHT_EUROPE),
    "Europe/Paris": (60, DAYLIGHT_EUROPE),
    "Europe/Berlin": (60, DAYLIGHT_EUROPE),
    "Europe/Madrid": (60, DAYLIGHT_EUROPE),
    "Europe/Rome": (60, DAYLIGHT_EUROPE),
    "Europe/Moscow": (180, None),
    "Europe/Istanbul": (180, None),
    # The Middle East and Asia.
    "Asia/Dubai": (240, None),
    "Asia/Qatar": (180, None),
    "Asia/Riyadh": (180, None),
    "Asia/Tehran": (210, None),
    "Asia/Karachi": (300, None),
    "Asia/Kolkata": (330, None),
    "Asia/Colombo": (330, None),
    "Asia/Kathmandu": (345, None),
    "Asia/Dhaka": (360, None),
    "Asia/Bangkok": (420, None),
    "Asia/Singapore": (480, None),
    "Asia/Hong_Kong": (480, None),
    "Asia/Shanghai": (480, None),
    "Asia/Tokyo": (540, None),
    "Asia/Seoul": (540, None),
    # Australia and New Zealand, where the summer is the other way round.
    "Australia/Sydney": (600, DAYLIGHT_AUSTRALIA),
    "Australia/Melbourne": (600, DAYLIGHT_AUSTRALIA),
    "Australia/Perth": (480, None),
    "Pacific/Auckland": (720, DAYLIGHT_NEW_ZEALAND),
    # North America.
    "America/New_York": (-300, DAYLIGHT_UNITED_STATES),
    "America/Toronto": (-300, DAYLIGHT_UNITED_STATES),
    "America/Chicago": (-360, DAYLIGHT_UNITED_STATES),
    "America/Denver": (-420, DAYLIGHT_UNITED_STATES),
    "America/Phoenix": (-420, None),
    "America/Los_Angeles": (-480, DAYLIGHT_UNITED_STATES),
    # British Columbia stopped changing its clocks on 8 March 2026 and keeps
    # Pacific daylight time all year, so its clock no longer has a winter.
    "America/Vancouver": (-420, None),
    "America/Mexico_City": (-360, None),
    "America/Sao_Paulo": (-180, None),
    "America/Argentina/Buenos_Aires": (-180, None),
    # Africa.
    "Africa/Lagos": (60, None),
    "Africa/Nairobi": (180, None),
    "Africa/Johannesburg": (120, None),
    "Africa/Cairo": (120, DAYLIGHT_EGYPT),
}


#: The one place the table cannot answer for, so it is said rather than guessed:
#: Casablanca keeps summer time all year and drops it for Ramadan, which moves
#: eleven days earlier every year. A rule that cannot be written down is worse
#: than an honest sentence, so on a machine with no timezone database this city
#: is the one that says so.
#: A place whose clock was changed by law so recently that copies of the world's
#: time zone list still disagree about it. The table follows the law, because the
#: law is what the clock on the wall does; the hour-by-hour check lets these, and
#: only these, differ from an older list by an hour.
RECENTLY_CHANGED = {
    "America/Vancouver": "British Columbia kept summer time all year from March 2026",
}

NO_CLOCK_WITHOUT_DATABASE = ("Africa/Casablanca",)


def _sunday_of(year: int, month: int, which: str) -> datetime.date:
    """A Sunday in that month: the first, the second or the last one."""
    if which == "last":
        day = datetime.date(year, month, _days_in_month(year, month))
        return day - datetime.timedelta(days=(day.weekday() + 1) % 7)
    first = datetime.date(year, month, 1)
    first_sunday = first + datetime.timedelta(days=(6 - first.weekday()) % 7)
    return first_sunday + datetime.timedelta(weeks=int(which) - 1)


def _weekday_of(year: int, month: int, weekday: int, which: str) -> datetime.date:
    """A named weekday in that month: the last one, or the first, second, third."""
    if which == "last":
        day = datetime.date(year, month, _days_in_month(year, month))
        return day - datetime.timedelta(days=(day.weekday() - weekday) % 7)
    first = datetime.date(year, month, 1)
    wanted = first + datetime.timedelta(days=(weekday - first.weekday()) % 7)
    return wanted + datetime.timedelta(weeks=int(which) - 1)


def _days_in_month(year: int, month: int) -> int:
    if month == 12:
        return 31
    return (datetime.date(year, month + 1, 1) - datetime.timedelta(days=1)).day


def _at_utc(day: datetime.date, hour: int, minute: int = 0,
            local_offset: int = 0) -> datetime.datetime:
    """That local wall-clock moment, as the instant it happens in UTC."""
    return (datetime.datetime(day.year, day.month, day.day, hour, minute,
                              tzinfo=datetime.timezone.utc)
            - datetime.timedelta(minutes=local_offset))


def _in_daylight(rule: str, standard: int, moment: datetime.datetime) -> bool:
    """Whether summer time is in force there at that instant."""
    year = moment.year
    if rule == DAYLIGHT_EUROPE:
        start = _at_utc(_sunday_of(year, 3, "last"), 1)
        end = _at_utc(_sunday_of(year, 10, "last"), 1)
        return start <= moment < end
    if rule == DAYLIGHT_UNITED_STATES:
        start = _at_utc(_sunday_of(year, 3, "2"), 2, local_offset=standard)
        end = _at_utc(_sunday_of(year, 11, "1"), 2, local_offset=standard + 60)
        return start <= moment < end
    if rule == DAYLIGHT_AUSTRALIA:
        start = _at_utc(_sunday_of(year, 10, "1"), 2, local_offset=standard)
        end = _at_utc(_sunday_of(year, 4, "1"), 3, local_offset=standard + 60)
        return moment >= start or moment < end
    if rule == DAYLIGHT_NEW_ZEALAND:
        start = _at_utc(_sunday_of(year, 9, "last"), 2, local_offset=standard)
        end = _at_utc(_sunday_of(year, 4, "1"), 3, local_offset=standard + 60)
        return moment >= start or moment < end
    if rule == DAYLIGHT_EGYPT:
        # Egypt went back to summer time in 2023: from midnight on the last
        # Friday in April to midnight at the end of the last Thursday in October.
        start = _at_utc(_weekday_of(year, 4, 4, "last"), 0, local_offset=standard)
        last_thursday = _weekday_of(year, 10, 3, "last")
        end = _at_utc(last_thursday + datetime.timedelta(days=1), 0,
                      local_offset=standard + 60)
        return start <= moment < end
    return False


def _fallback_offset(zone: str, moment: datetime.datetime) -> Optional[int]:
    """How far ahead of UTC that zone is, from the table, or None if unknown."""
    entry = ZONE_CLOCKS.get(zone)
    if entry is None:
        return None
    standard, rule = entry
    if rule and _in_daylight(rule, standard, moment):
        return standard + 60
    return standard


def _zone_offset(zone: str, moment: datetime.datetime) -> Optional[int]:
    """Minutes ahead of UTC in that zone at that instant.

    The timezone database is asked first, because it knows every city and every
    change of rule. Windows Python has no database to read, and on that machine
    the table above answers instead of an apology.
    """
    try:
        from zoneinfo import ZoneInfo

        offset = moment.astimezone(ZoneInfo(zone)).utcoffset()
        if offset is not None:
            return int(offset.total_seconds() // 60)
    except Exception:
        pass
    return _fallback_offset(zone, moment)


def _number(word: str) -> Optional[float]:
    """A number out of what he said, including the words people use."""
    said = (word or "").strip().lower().replace(",", "")
    if not said:
        return None
    words = {"a": 1.0, "an": 1.0, "one": 1.0, "two": 2.0, "three": 3.0, "four": 4.0,
             "five": 5.0, "six": 6.0, "seven": 7.0, "eight": 8.0, "nine": 9.0,
             "ten": 10.0, "eleven": 11.0, "twelve": 12.0, "fifteen": 15.0,
             "twenty": 20.0, "thirty": 30.0, "forty": 40.0, "fifty": 50.0,
             "hundred": 100.0, "thousand": 1000.0, "half": 0.5, "quarter": 0.25}
    if said in words:
        return words[said]
    try:
        return float(said)
    except ValueError:
        return None


def _clean_number(value: float) -> str:
    """A number the way a person says it: no trailing zeroes, no exponent."""
    if abs(value - round(value)) < 0.0005:
        return str(int(round(value)))
    text = ("%.6f" % value).rstrip("0").rstrip(".")
    return text


@registry.command(
    "spell",
    "Says a word letter by letter, so a word you cannot see can be checked.",
    "spell <word>",
    category="everyday",
    aliases=("spelling",),
    example="spell necessary",
)
def cmd_spell(ctx, args):
    word = " ".join(args).strip()
    if not word:
        return fail("Say the word after it, like this: spell necessary")
    letters: List[str] = []
    for character in word:
        if character.isalpha():
            letters.append(LETTER_NAMES.get(character.lower(), character.lower()))
        elif character.isdigit():
            letters.append(character)
        elif character == " ":
            letters.append("space")
        elif character in "-_":
            letters.append("hyphen" if character == "-" else "underscore")
        elif character == ".":
            letters.append("dot")
        elif character == "@":
            letters.append("at")
    if not letters:
        return fail("There are no letters in that to spell.")
    return ok(word + " is spelled: " + ", ".join(letters) + ".")


def convert_amount(amount: float, source: str, target: str) -> str:
    """One conversion, said as one sentence. Raises ValueError when it cannot."""
    from_unit = (source or "").strip().lower()
    to_unit = (target or "").strip().lower()
    if from_unit in TEMPERATURES and to_unit in TEMPERATURES:
        first = TEMPERATURES[from_unit]
        second = TEMPERATURES[to_unit]
        celsius = amount
        if first == "fahrenheit":
            celsius = (amount - 32.0) * 5.0 / 9.0
        elif first == "kelvin":
            celsius = amount - 273.15
        if second == "fahrenheit":
            answer = celsius * 9.0 / 5.0 + 32.0
        elif second == "kelvin":
            answer = celsius + 273.15
        else:
            answer = celsius
        return (_clean_number(amount) + " degrees " + first + " is "
                + _clean_number(answer) + " degrees " + second + ".")
    if from_unit not in UNITS or to_unit not in UNITS:
        unknown = from_unit if from_unit not in UNITS else to_unit
        return ("I do not know " + unknown + ". I can do length, weight, volume, time "
                "and temperatures: for example convert 10 km to miles.")
    kind, factor = UNITS[from_unit]
    other_kind, other_factor = UNITS[to_unit]
    if kind != other_kind:
        return ("Those are different things: " + from_unit + " is " + kind + " and "
                + to_unit + " is " + other_kind + ". I will not mix them.")
    answer = amount * factor / other_factor
    return (_clean_number(amount) + " " + from_unit + " is " + _clean_number(answer)
            + " " + to_unit + ".")


@registry.command(
    "convert",
    "Converts a number between units, or a temperature between scales.",
    "convert <number> <from> to <to>",
    category="everyday",
    aliases=("conversion",),
    example="convert 10 km to miles",
)
def cmd_convert(ctx, args):
    words = [word for word in args if word.lower() not in ("to", "in", "into")]
    if len(words) < 3:
        return fail("Say it like this: convert 10 km to miles, or convert 30 c to f.")
    amount = _number(words[0])
    if amount is None:
        return fail("I need a number first: convert 10 km to miles.")
    return ok(convert_amount(amount, words[1], words[2]))


def _date_from(text: str, today: Optional[datetime.date] = None) -> Optional[datetime.date]:
    """A date out of what he said, or None. English months, and the plain forms."""
    said = " ".join((text or "").lower().split())
    base = today or datetime.date.today()
    if not said:
        return None
    if said in ("today", "now"):
        return base
    if said == "tomorrow":
        return base + datetime.timedelta(days=1)
    if said == "yesterday":
        return base - datetime.timedelta(days=1)
    for pattern in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%d %B %Y", "%d %b %Y",
                    "%B %d %Y", "%b %d %Y", "%d %B", "%d %b", "%B %d", "%b %d"):
        try:
            parsed = datetime.datetime.strptime(said, pattern).date()
        except ValueError:
            continue
        if "%Y" not in pattern:
            # No year said: the next time that day comes round.
            candidate = parsed.replace(year=base.year)
            if candidate < base:
                candidate = candidate.replace(year=base.year + 1)
            return candidate
        return parsed
    return None


@registry.command(
    "until",
    "Says how many days there are between today and a date, or between two dates.",
    "until <date>",
    category="everyday",
    aliases=("daysuntil", "howlong"),
    example="until 23 january",
)
def cmd_until(ctx, args):
    said = " ".join(args).strip()
    if not said:
        return fail("Say the date after it: until 23 january, or until 2027-01-23.")
    when = _date_from(said)
    if when is None:
        return fail("I could not read that date. Say it as until 23 january, or "
                    "until 2027-01-23.")
    today = datetime.date.today()
    days = (when - today).days
    pretty = when.strftime("%d %B %Y").lstrip("0")
    if days == 0:
        return ok("That is today, " + pretty + ".")
    if days == 1:
        return ok("Tomorrow, " + pretty + ".")
    if days == -1:
        return ok("That was yesterday, " + pretty + ".")
    if days > 1:
        weeks = days // 7
        extra = ""
        if weeks:
            extra = " That is " + str(weeks) + (" week" if weeks == 1 else " weeks")
            rest = days % 7
            extra += (" and " + str(rest) + (" day" if rest == 1 else " days")) if rest else ""
            extra += "."
        return ok(str(days) + " days until " + pretty + "." + extra)
    return ok(str(-days) + " days since " + pretty + ".")


@registry.command(
    "worldtime",
    "Says the time in another city, and how far ahead or behind it is.",
    "worldtime <city>",
    category="everyday",
    aliases=("clock", "timein"),
    example="worldtime london",
)
def cmd_worldtime(ctx, args):
    said = " ".join(args).strip().lower()
    if not said:
        return fail("Say the city after it: worldtime london.")
    zone = CITIES.get(said)
    if zone is None:
        known = ", ".join(("london", "delhi", "dubai", "new york", "tokyo",
                           "sydney", "singapore", "moscow"))
        return fail("I do not know the time in " + said + " yet. I know these: "
                    + known + ", and more.")
    now_utc = datetime.datetime.now(datetime.timezone.utc)
    minutes = _zone_offset(zone, now_utc)
    if minutes is None:
        return fail("The timezone for " + said + " could not be read on this machine.")
    there = now_utc + datetime.timedelta(minutes=minutes)
    here = datetime.datetime.now().astimezone()
    mine = here.utcoffset() or datetime.timedelta()
    difference = minutes - int(mine.total_seconds() // 60)
    if difference == 0:
        same = "the same time as here"
    elif difference > 0:
        hours, minutes = divmod(abs(difference), 60)
        same = (str(hours) + " hour" + ("" if hours == 1 else "s")
                + (" " + str(minutes) + " minutes" if minutes else "") + " ahead of here")
    else:
        hours, minutes = divmod(abs(difference), 60)
        same = (str(hours) + " hour" + ("" if hours == 1 else "s")
                + (" " + str(minutes) + " minutes" if minutes else "") + " behind here")
    clock = there.strftime("%H:%M").lstrip("0")
    return ok("It is " + clock + " in " + said.title() + ", " + same + ".")


@registry.command(
    "random",
    "Flips a coin, rolls a die, or picks one of the things you list.",
    "random [coin | dice | <one> or <another> ...]",
    category="everyday",
    aliases=("dice", "coin"),
    example="pick tea or coffee",
)
def cmd_random(ctx, args):
    said = " ".join(args).strip()
    lower = said.lower()
    if not said or lower in ("coin", "a coin", "flip a coin", "flip"):
        return ok("Heads." if _random.SystemRandom().random() < 0.5 else "Tails.")
    if lower in ("dice", "die", "a dice", "a die", "roll a dice", "roll a die"):
        return ok(str(_random.SystemRandom().randint(1, 6)) + ".")
    choices = [part.strip(" .") for part in re.split(r"\s+or\s+|,", said) if part.strip(" .")]
    if len(choices) < 2:
        return fail("Give me at least two things to choose between, like: pick tea or coffee.")
    chosen = _random.SystemRandom().choice(choices)
    return ok(chosen + ".")


@registry.command(
    "percent",
    "Works out a percentage of a number, or what percentage one number is of another.",
    "percent <n> of <m>  |  percent <n> out of <m>",
    category="everyday",
    aliases=("percentage",),
    example="percent 15 of 2400",
)
def cmd_percent(ctx, args):
    said = " ".join(args).strip().lower()
    if not said:
        return fail("Say it like this: percent 15 of 2400.")
    match = re.match(r"^([\w.,]+)\s+(?:percent\s+)?of\s+([\w.,]+)$", said)
    if match:
        part = _number(match.group(1))
        whole = _number(match.group(2))
        if part is None or whole is None:
            return fail("I need two numbers: percent 15 of 2400.")
        return ok(_clean_number(part * whole / 100.0) + ".")
    match = re.match(r"^([\w.,]+)\s+out\s+of\s+([\w.,]+)$", said)
    if match:
        part = _number(match.group(1))
        whole = _number(match.group(2))
        if part is None or whole is None or not whole:
            return fail("I need two numbers: percent 45 out of 60.")
        return ok(_clean_number(part * 100.0 / whole) + " percent.")
    numbers = re.findall(r"[\d.,]+", said)
    if len(numbers) == 2:
        part, whole = _number(numbers[0]), _number(numbers[1])
        if part is not None and whole:
            return ok(_clean_number(part * whole / 100.0) + ".")
    return fail("Say it like this: percent 15 of 2400, or percent 45 out of 60.")


#: How fast the voice talks, as the app stores it: a step from -10 (slowest) to
#: 10 (fastest), which every voice engine turns into its own number.
RATE_STEP = 1
RATE_LIMITS = (-10, 10)


def _speech_rate(config) -> int:
    try:
        return int(config.get("speech_rate") or 0)
    except Exception:
        return 0


def _set_rate(ctx, step: int, word: str) -> Result:
    """One step faster or slower, said plainly, and kept for next time."""
    rate = max(RATE_LIMITS[0], min(RATE_LIMITS[1], _speech_rate(ctx.config) + step))
    if rate == _speech_rate(ctx.config):
        return ok("It is already as " + ("fast" if step > 0 else "slow")
                  + " as it goes.")
    try:
        ctx.config.set("speech_rate", rate)
        ctx.config.save()
    except Exception:
        return fail("The speed could not be saved on this machine.")
    try:
        ctx.speaker.rate = rate
    except Exception:
        pass
    if rate == 0:
        return ok("Back to the normal speed.")
    return ok("Speaking " + word + " than before.")


@registry.command(
    "slower",
    "Makes the voice speak more slowly, a step at a time.",
    "slower",
    category="everyday",
    aliases=("speakslower", "slowspeech"),
    example="slower",
)
def cmd_slower(ctx, args):
    return _set_rate(ctx, -RATE_STEP, "slower")


@registry.command(
    "faster",
    "Makes the voice speak more quickly, a step at a time.",
    "faster",
    category="everyday",
    aliases=("speakfaster", "speedspeech"),
    example="faster",
)
def cmd_faster(ctx, args):
    return _set_rate(ctx, RATE_STEP, "faster")
