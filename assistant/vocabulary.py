"""The words he says, put in front of the ear before it listens.

A recogniser hears a name it has never seen as the nearest word it does know.
"Unigram" comes back as "unigram", as "Uni gram", or - when the sound is
unclear - as one letter, and then the app opens whatever that letter found.
Two things fix that, and both of them live here.

The first is the hint. Whisper takes a line of text as the context for the
sentence it is about to read, so the names he actually says are put in front of
it before it listens. A word in that line is a word it is far more likely to
write down.

The second is the repair. The hint cannot be perfect, so the words that come
back are compared with the same list: a word one letter away from a program he
has, or one that sounds like it, is put right - but only when there is exactly
one word it could be. Two candidates is a guess, and a guess here opens the
wrong program.

Nothing in this file touches the microphone or the model. It is the list, the
line handed to the engine, and the tidy-up of what comes back.
"""
from __future__ import annotations

import re
from typing import Dict, List, Optional, Sequence, Tuple

#: The names this program is built around: the programs he opens, the screen
#: readers he uses, and the places his own work lives. They are written the way
#: they should appear in the words he sees, because that is what the repair
#: puts back.
BUILT_IN: Tuple[str, ...] = (
    # The programs he opens by voice.
    "Unigram", "Telegram", "WhatsApp", "Notepad", "Word", "Excel",
    "PowerPoint", "Chrome", "Google Chrome", "Edge", "Firefox", "Brave",
    "File Explorer", "Command Prompt", "Task Manager", "Settings", "Paint",
    "Calculator", "Visual Studio Code", "VS Code", "YouTube", "Gmail",
    # The places on the machine he opens by name.
    "Downloads", "Documents", "Desktop", "Pictures", "Music", "Videos",
    "Recycle Bin", "Control Panel", "Device Manager",
    # The screen readers, which he says by name all day.
    "NVDA", "JAWS", "Narrator", "TalkBack", "Jieshuo", "Commentary",
    # What he studies and where.
    "Amity", "Amity Online", "Instinct", "Great Learning",
    # His own work, which no recogniser has ever heard of.
    "All-in-One Assistant Pro", "All in One Assistant Pro",
    "Blind Tech Foundation",
)

#: Words that are only worth hinting at when the person has asked for them,
#: because they belong to one machine and not to everybody's.
#: (Kept empty on purpose: every extra name in the hint costs a little of the
#: sentence's room, so the list stays to what is really said.)

#: How long the hint may be. Whisper reads it as the sentence before the
#: sentence, and a hint longer than a sentence starts to be read back as one.
PROMPT_LIMIT = 700

#: Words shorter than this are never repaired. Two letters is not enough
#: evidence to say which of several names was meant, and the repair must never
#: invent a program out of a sound.
SHORTEST = 3

#: How many letters a word may be away from a name and still be put right. A
#: long name may lose or gain two letters; a short one only one, because at
#: three or four letters two edits is a different word.
def _allowance(length: int) -> int:
    if length >= 8:
        return 2
    if length >= 4:
        return 1
    return 0


#: Words that are commands in their own right, or too common to touch. A
#: repair here would turn a working command into a program name.
KEEP = frozenset({
    "a", "about", "all", "and", "app", "are", "at", "back", "be", "by", "can",
    "close", "copy", "cut", "do", "down", "for", "from", "get", "go", "have",
    "help", "how", "i", "in", "is", "it", "just", "list", "me", "more", "my",
    "no", "not", "of", "off", "on", "open", "or", "out", "paste", "play",
    "please", "read", "run", "say", "search", "set", "settings", "show", "stop", "tell",
    "that", "the", "this", "to", "turn", "up", "what", "when", "where", "who",
    "why", "with", "yes", "you", "your",
})

PUNCTUATION = ".,!?;:\"'()[]{}<>-–—/\\|`~*_=+&^%$#@"


def _bare(word: str) -> str:
    """The word without the punctuation around it."""
    return (word or "").strip(PUNCTUATION)


def _tail(word: str) -> str:
    """The punctuation that came after the word, so it can be put back."""
    text = word or ""
    stripped = text.rstrip(PUNCTUATION)
    return text[len(stripped):]


def _split(value: str) -> List[str]:
    """The names in a setting, however they were separated."""
    return [part.strip() for part in re.split(r"[,;\n]+", value or "") if part.strip()]


def extra(config) -> List[str]:
    """The names the person added themselves, from the words setting."""
    if config is None:
        return []
    try:
        value = config.get("stt_words") or ""
    except Exception:
        return []
    return _split(str(value))


#: The programs the app can open by name. Read here, once, at import: a phrase
#: is not the place to be importing command modules, and the list is fixed.
try:
    from .commands import apps as _apps
except Exception:  # a copy without the command modules still hears
    _apps = None


def program_names() -> List[str]:
    """The programs the app can open by name, spelled the way it calls them."""
    if _apps is None:
        return []
    names: List[str] = []
    try:
        for _key, (_target, label) in _apps.KNOWN_APPS.items():
            if label and label not in names:
                names.append(label)
    except Exception:
        return []
    return names


def words(config=None) -> List[str]:
    """Every name worth hinting at and repairing to, in a settled order.

    The order matters twice: it is the order of the hint, and it decides which
    spelling wins when the same name is written two ways. What he added himself
    comes first, because it is the most likely thing on his machine to be new.
    """
    seen: Dict[str, str] = {}
    for name in list(extra(config)) + list(BUILT_IN) + program_names():
        text = " ".join(str(name or "").split())
        if not text:
            continue
        key = text.lower()
        if key not in seen:
            seen[key] = text
    return list(seen.values())


def prompt(config=None, limit: int = PROMPT_LIMIT) -> str:
    """The line handed to the recogniser before it listens.

    It reads as a sentence about the speaker rather than a list of bare words,
    because that is the shape the engine was trained on, and it is cut at a
    word boundary so no name is ever half given.
    """
    names = words(config)
    if not names:
        return ""
    head = "The speaker says these names: "
    chosen: List[str] = []
    length = len(head)
    for name in names:
        piece = name + (", " if chosen else "")
        if length + len(piece) > limit:
            break
        chosen.append(name)
        length += len(piece)
    if not chosen:
        return ""
    return head + ", ".join(chosen) + "."


def hotwords(config=None, commands: Sequence[str] = (), limit: int = 220) -> str:
    """The words put in front of the decoder: his names first, then the commands.

    A recogniser is more likely to write a word it has been told about. This is
    a different setting from the sentence in ``prompt``: that one is context the
    model reads, this one is the list it is nudged towards, and it is what stops
    a name he says every day coming back as something else.
    """
    chosen: List[str] = []
    length = 0
    for name in list(words(config)) + list(commands):
        piece = (", " if chosen else "") + name
        if length + len(piece) > limit:
            break
        chosen.append(name)
        length += len(piece)
    return ", ".join(chosen)


def canonical(word: str, vocabulary: Sequence[str]) -> str:
    """The spelling this name has in the list, if it is in the list at all."""
    low = (word or "").strip().lower()
    for name in vocabulary:
        if name.lower() == low:
            return name
    return ""


def _distance(left: str, right: str, most: int) -> int:
    """How many letters apart two words are, or more than ``most``.

    Two letters the wrong way round are one mistake, not two: "timres" for
    "timers" is exactly how a recogniser writes a word it nearly knew. The table
    is small - these are words, not sentences - so it is worked out in full; the
    only shortcut is the one that cannot be wrong, a length difference already
    larger than the allowance.
    """
    if left == right:
        return 0
    if abs(len(left) - len(right)) > most:
        return most + 1
    before_previous: List[int] = []
    previous = list(range(len(right) + 1))
    for i, char in enumerate(left, start=1):
        current = [i]
        for j, other in enumerate(right, start=1):
            cost = 0 if char == other else 1
            best = min(previous[j] + 1, current[j - 1] + 1, previous[j - 1] + cost)
            if (i > 1 and j > 1 and char == right[j - 2] and left[i - 2] == other):
                best = min(best, before_previous[j - 2] + 1)
            current.append(best)
        before_previous = previous
        previous = current
    return previous[-1]


def _sounds(word: str) -> Tuple[str, str]:
    """The two ways a word sounds, as hinglish compares them."""
    try:
        from . import hinglish

        return hinglish.key(word), hinglish.key2(word)
    except Exception:
        return "", ""


def _by_sound(word: str, vocabulary: Sequence[str]) -> str:
    """The one name this word sounds like, or nothing when it is none or many."""
    if len(word) < SOUND_SHORTEST:
        return ""
    exact, loose = _sounds(word)
    if not exact:
        return ""
    first: List[str] = []
    second: List[str] = []
    for name in vocabulary:
        if len(name.split()) != 1:
            continue
        name_exact, name_loose = _sounds(name)
        if name_exact and name_exact == exact:
            first.append(name)
        elif name_loose and name_loose == loose:
            second.append(name)
    for group in (first, second):
        if len(group) == 1:
            return group[0]
    return ""


def _nearest(word: str, vocabulary: Sequence[str]) -> str:
    """The one name this word is a letter or two away from, or nothing.

    A tie is not repaired. "code" is one letter from "node" and one letter from
    "codes", and which of those he said is not something a spelling can settle.
    """
    if len(word) < SHORTEST:
        return ""
    allowance = _allowance(len(word))
    if allowance == 0:
        return ""
    best: List[str] = []
    best_distance = allowance + 1
    for name in vocabulary:
        if len(name.split()) != 1:
            continue
        distance = _distance(word, name.lower(), allowance)
        if distance > allowance:
            continue
        if distance < best_distance:
            best_distance = distance
            best = [name]
        elif distance == best_distance:
            best.append(name)
    return best[0] if len(best) == 1 else ""


#: A sound is only evidence for a word long enough to have one. Four letters
#: that share a consonant skeleton are often two different words - "door" and
#: "dir" sound nothing alike - so sound is used from five letters up.
SOUND_SHORTEST = 5


def _by_sound_all(word: str, choices: Sequence[str]) -> List[str]:
    """Every name this word sounds like, not just the one it must be."""
    if len(word) < SOUND_SHORTEST:
        return []
    exact, loose = _sounds(word)
    if not exact:
        return []
    found: List[str] = []
    for name in choices:
        if len(name.split()) != 1:
            continue
        name_exact, name_loose = _sounds(name)
        if (name_exact and name_exact == exact) or (name_loose and name_loose == loose):
            found.append(name)
    return found


def candidates(word: str, choices: Sequence[str]) -> List[str]:
    """Every name this word could be, by spelling or by sound.

    One name is a correction. Two names is a question for him, and the caller
    asks it rather than choosing - which is the whole reason this is a list.
    """
    bare = _bare(word)
    low = bare.lower()
    if not low or len(low) < SHORTEST:
        return []
    spelled = canonical(bare, choices)
    if spelled:
        return [spelled]
    allowance = _allowance(len(low))
    found: List[str] = []
    if allowance:
        for name in choices:
            if len(name.split()) != 1:
                continue
            if _distance(low, name.lower(), allowance) <= allowance:
                found.append(name)
    if not found:
        found = _by_sound_all(low, choices)
    return sorted(set(found))


def one_word(word: str, vocabulary: Sequence[str]) -> str:
    """The name this single word should have been, or the word unchanged."""
    bare = _bare(word)
    if not bare:
        return word
    low = bare.lower()
    tail = _tail(word)
    if low in KEEP or len(low) < SHORTEST:
        return word
    spelled = canonical(bare, vocabulary)
    if spelled:
        return spelled + tail
    found = _nearest(low, vocabulary) or _by_sound(low, vocabulary)
    return (found + tail) if found else word


def _joined(pair: str, vocabulary: Sequence[str]) -> str:
    """A name that was heard as two words, or nothing."""
    low = pair.lower().replace("-", "").replace(" ", "")
    for name in vocabulary:
        squeezed = name.lower().replace("-", "").replace(" ", "")
        if squeezed == low:
            return name
        if len(squeezed) >= 5 and _distance(squeezed, low, 1) <= 1:
            return name
    return ""


def repair(text: str, vocabulary: Optional[Sequence[str]] = None) -> Tuple[str, List[Tuple[str, str]]]:
    """The sentence with the names in it put right, and what was changed.

    Two passes, and neither of them guesses. First a pair of words that is
    really one name is joined ("uni gram", "note pad"). Then each word that is
    not a command and not a common word is compared with the list, and changed
    only when exactly one name matches it by spelling or by sound.

    Hindi letters are left alone: what the streaming ear writes in Devanagari is
    read by hinglish, which knows how Hindi is written, and this file would only
    make a mess of it.
    """
    line = " ".join((text or "").split())
    if not line:
        return "", []
    try:
        from . import hinglish

        if hinglish.has_devanagari(line):
            return line, []
    except Exception:
        pass
    names = list(vocabulary) if vocabulary is not None else words()
    if not names:
        return line, []
    fixes: List[Tuple[str, str]] = []

    # Two passes, because the two things feed each other: joining a split name
    # can leave two words that are themselves one name - "file ex plorer" is
    # "file" and "Explorer" after the first pass, and "File Explorer" after the
    # second. A pass that changes nothing ends it.
    text = line
    for _round in range(3):
        before = text
        text = _join_pass(text, names, fixes)
        text = _word_pass(text, names, fixes)
        if text == before:
            break
    return text, fixes


def _join_pass(line: str, names: Sequence[str], fixes: List[Tuple[str, str]]) -> str:
    """One name heard as two words: joined before anything else looks at them."""
    words_in = line.split()
    joined: List[str] = []
    index = 0
    while index < len(words_in):
        if index + 1 < len(words_in) and _bare(words_in[index]).lower() not in KEEP:
            # "a telegram" is two words and stays two words: joining them because
            # the letters are close would eat a word of his sentence. A pair that
            # starts with a word like "a", "the" or "my" is never one name.
            pair = _bare(words_in[index]) + " " + _bare(words_in[index + 1])
            name = _joined(pair, names)
            if name:
                joined.append(name + _tail(words_in[index + 1]))
                if pair != name:
                    fixes.append((pair, name))
                index += 2
                continue
        joined.append(words_in[index])
        index += 1
    return " ".join(joined)


def _word_pass(line: str, names: Sequence[str], fixes: List[Tuple[str, str]]) -> str:
    """Each word on its own: the name it should have been, or the word unchanged."""
    out: List[str] = []
    for word in line.split():
        fixed = one_word(word, names)
        bare_heard, bare_fixed = _bare(word), _bare(fixed)
        if bare_heard != bare_fixed:
            fixes.append((bare_heard, bare_fixed))
        out.append(fixed)
    return " ".join(out)


def looks_like_a_path(text: str) -> bool:
    """Whether this is somewhere on the machine or on the web, not a name.

    A path needs no list to be understood: it carries its own shape, and a
    sentence that opens one is a command whatever is in the list.
    """
    said = (text or "").strip().strip("\"'")
    if not said:
        return False
    if "://" in said or "\\" in said or "/" in said or ":" in said:
        return True
    if said.startswith("~") or said.startswith("."):
        return True
    # A file name with an extension: notes.txt, report.docx
    tail = said.rsplit(" ", 1)[-1]
    return "." in tail and not tail.endswith(".") and len(tail.split(".")[-1]) <= 5


def knows(text: str, vocabulary: Optional[Sequence[str]] = None) -> bool:
    """Whether this is a name the app can act on, and not just a sound.

    True when the whole text is a name in the list, when it sounds like one, or
    when it is one letter away from one. A path is always true: it explains
    itself. Anything else is not a name yet - "yoonik goy", which is how the
    Hindi ear spells a word it has never heard, is the example that matters.
    """
    said = " ".join((text or "").split()).strip(" .,!?")
    if not said:
        return False
    if looks_like_a_path(said):
        return True
    names = list(vocabulary) if vocabulary is not None else words()
    if canonical(said, names):
        return True
    if one_word(said, names) != said:
        return True
    # The last word, for "open the notepad" and for a sentence that carries a
    # name at the end of it.
    tail = said.split()[-1]
    return canonical(tail, names) != "" or one_word(tail, names) != tail


def describe(config=None) -> str:
    """One line for the report and the settings, saying what is in the list."""
    names = words(config)
    added = extra(config)
    line = (str(len(names)) + " names are given to the recogniser before it listens, "
            "and the words it hears are put right against the same list")
    if added:
        line += (". " + str(len(added)) + " of them are yours: "
                 + ", ".join(added[:6]) + ("..." if len(added) > 6 else ""))
    return line + "."
