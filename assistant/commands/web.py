"""Searching the web and opening addresses."""
from __future__ import annotations

from urllib.parse import quote_plus

from .. import winutil
from ..registry import registry
from ..result import fail, ok

SEARCH_URL = "https://duckduckgo.com/?q="


@registry.command(
    "search",
    "Searches the web in your browser.",
    "search <words>",
    category="web",
    aliases=("google", "dhundo"),
    example="search weather in Bhubaneswar",
)
def cmd_search(ctx, args):
    query = " ".join(args).strip()
    if query.lower().startswith("for "):
        query = query[4:].strip()
    if not query:
        return fail("What should I search for? For example: search weather today.")
    url = SEARCH_URL + quote_plus(query)
    worked, message = winutil.open_target(url)
    if not worked:
        return fail(message + " The search address is: " + url)
    return ok("Searching the web for " + query + ". " + message)

@registry.command(
    "weather",
    "Says the weather now, for your place or one you name.",
    "weather [city]",
    category="web",
    aliases=("mausam", "temperature"),
    example="weather Bhubaneswar",
    slow=True,
)
def cmd_weather(ctx, args):
    from .. import place, weather

    # Never an empty place: an empty place is what made the service answer with
    # the town of the network instead of the town he lives in.
    where = place.locate(ctx.config, " ".join(args).strip())
    try:
        said = weather.describe(where.query, note=place.note_for(where))
    except weather.WeatherError as exc:
        return fail(str(exc) + " Nothing else happened.")
    return ok(said)


@registry.command(
    "place",
    "Says the place the weather uses for you, or sets it.",
    "place [place name]",
    category="web",
    aliases=("myplace",),
    example="place Baripada",
)
def cmd_place(ctx, args):
    from .. import place

    asked = " ".join(args).strip()
    if asked:
        return ok(place.remember(ctx.config, asked))
    return ok(place.describe_choice(ctx.config))

@registry.command(
    "news",
    "Reads a few headlines, when you have turned news on.",
    "news",
    category="web",
    aliases=("headlines", "samachar"),
    example="news",
    slow=True,
)
def cmd_news(ctx, args):
    from .. import news, style

    if not style.news_enabled(ctx.config):
        return ok("News is off. Turn it on with: settings set news_enabled yes")
    try:
        said = news.say()
    except news.NewsError as exc:
        return fail(str(exc) + " Nothing else happened.")
    return ok(said)
