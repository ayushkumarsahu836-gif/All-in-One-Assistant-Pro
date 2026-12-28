"""What he says in Hindi, read as the command he meant.

The streaming recogniser writes Hindi in Devanagari. He says "open notepad" and
it comes back as ओपन नोटपैड, and nothing in the command table can match that:
the command is an English word, and the letters are not.

Two steps turn it back into something the app already understands.

The script is transliterated to Latin, so the words can be compared at all. Then
the Hindi words that mean a command are replaced with the English word for the
same thing: खोलो is open, बंद is close. What is left - his English words, written
in Devanagari - is matched by sound rather than by spelling, so नोटपैड finds
notepad even though no two letters of it agree.

Hindi puts the verb last and English puts it first, so a verb found anywhere in
the sentence is moved to the front before the sentence is read. That is what
turns "नोटपैड खोलो" into "open notepad" rather than "notepad open".

Nothing here guesses at meaning. A word it does not know is left exactly as it
was transliterated, so a sentence it cannot read still reaches the sentence
layer and then the model, rather than being quietly turned into a different
command.
"""
from __future__ import annotations

from typing import Dict, Iterable, List, Sequence

#: Devanagari, which is what the Hindi models write.
FIRST = 0x0900
LAST = 0x097F

CONSONANTS = {
    "क": "k", "ख": "kh", "ग": "g", "घ": "gh", "ङ": "n",
    "च": "ch", "छ": "chh", "ज": "j", "झ": "jh", "ञ": "n",
    "ट": "t", "ठ": "th", "ड": "d", "ढ": "dh", "ण": "n",
    "त": "t", "थ": "th", "द": "d", "ध": "dh", "न": "n",
    "प": "p", "फ": "ph", "ब": "b", "भ": "bh", "म": "m",
    "य": "y", "र": "r", "ल": "l", "व": "v", "श": "sh",
    "ष": "sh", "स": "s", "ह": "h", "ळ": "l",
    "क़": "q", "ख़": "kh", "ग़": "g", "ज़": "z", "ड़": "r",
    "ढ़": "rh", "फ़": "f", "य़": "y",
}

INDEPENDENT_VOWELS = {
    "अ": "a", "आ": "aa", "इ": "i", "ई": "ee", "उ": "u", "ऊ": "oo",
    "ऋ": "ri", "ॠ": "ri", "ऌ": "li", "ए": "e", "ऐ": "ai", "ओ": "o",
    "औ": "au", "ऑ": "o", "ऍ": "e", "ऎ": "e", "ऒ": "o",
}

MATRAS = {
    "ा": "aa", "ि": "i", "ी": "ee", "ु": "u", "ू": "oo", "ृ": "ri",
    "ॄ": "ri", "ॢ": "li", "े": "e", "ै": "ai", "ो": "o", "ौ": "au",
    "ॉ": "o", "ॅ": "e", "ॆ": "e", "ॊ": "o",
}

SIGNS = {"ं": "n", "ँ": "n", "ः": "h", "ऽ": "", "ॐ": "om", "॰": "."}

VIRAMA = "्"
NUKTA = "़"

DIGITS = {"०": "0", "१": "1", "२": "2", "३": "3", "४": "4",
          "५": "5", "६": "6", "७": "7", "८": "8", "९": "9"}

#: The punctuation a sentence arrives with, kept as it was.
PUNCTUATION = ".,!?;:'\"-–—()[]{}"

#: What the Hindi words that mean a command are, written out as they are
#: transliterated. Every spelling that is heard in practice is listed, because
#: the same word is written several ways by several speakers.
COMMAND_WORDS = {
    "open": ("kholo", "khol", "kholiye", "kholna", "kholo", "kholde", "kholo"),
    "close": ("band", "bandh", "bandkaro", "bnd"),
    "start": ("shuru", "chaalu", "chalu", "shuruu"),
    "stop": ("roko", "ruko", "rok", "ruk", "bandkaro"),
    "play": ("bajao", "baja", "chalao", "chala", "bajado"),
    "pause": ("thahro", "ruko", "thehro"),
    "increase": ("badhao", "badha", "tez", "zyada"),
    "decrease": ("ghatao", "ghata", "kam", "dheere"),
    "volume": ("awaz", "aawaz", "avaz", "volume", "awaaz"),
    "settings": ("settings", "setting", "setings"),
    "search": ("khojo", "khoj", "dhundho", "dhoondo", "search"),
    "write": ("likho", "likh", "likhna", "type"),
    "read": ("padho", "padh", "padhna"),
    "yes": ("haan", "han", "ha", "yes", "haanji"),
    "no": ("nahi", "nahin", "na", "no"),
    "time": ("samay", "time", "vakt"),
    "today": ("aaj", "today"),
    "weather": ("mausam", "weather"),
    "screenshot": ("screenshot", "skrinshot"),
    "note": ("note", "not"),
    "file": ("file", "fail"),
    "screen": ("screen", "skrin"),
    "music": ("sangeet", "gana", "ganaa", "music"),
    "next": ("agla", "aglaa", "next"),
    "previous": ("pichla", "pichlaa", "previous"),
    "restart": ("restart", "dobara"),
    "delete": ("mitao", "mita", "delete", "hatao"),
    "help": ("madad", "help", "sahayata"),
    "save": ("sav", "save", "surakshit"),
}

#: Words that carry no command: the "do it" of a Hindi sentence. They are
#: dropped rather than passed on, so "नोटपैड खोलो करो" is still "open notepad".
FILLER = ("karo", "kar", "karna", "kijiye", "kijie", "kripa", "kripya",
          "zara", "jara", "please", "abhi", "hai", "hain", "ko", "ka", "ki",
          "ke", "mein", "me", "se", "par", "ek", "thoda",
          "kya", "kyaa", "kaise", "kaun", "kab", "kahan", "batao", "bataao",
          "bata", "lo", "le", "do", "de", "dena", "lena", "chalo", "accha")

#: The words that mean "do this", which belong at the front of the sentence in
#: English even though Hindi puts them last.
VERBS = ("open", "close", "start", "stop", "play", "pause", "increase",
         "decrease", "search", "write", "read", "restart", "delete", "save",
         "help", "next", "previous")

#: Letters that are folded together before two words are compared by sound.
SOUND_ALIKE = (("ph", "f"), ("kh", "k"), ("gh", "g"), ("th", "t"),
               ("dh", "d"), ("bh", "b"), ("ch", "c"), ("sh", "s"),
               ("jh", "j"), ("zh", "j"), ("aa", "a"), ("ee", "i"),
               ("oo", "u"), ("ai", "e"), ("au", "o"), ("w", "v"),
               ("z", "j"), ("q", "k"), ("x", "ks"))

VOWELS = "aeiou"


def has_devanagari(text: str) -> bool:
    """Whether any of the words are written in Devanagari at all."""
    return any(FIRST <= ord(ch) <= LAST for ch in (text or ""))


def _is_letter(ch: str) -> bool:
    return FIRST <= ord(ch) <= LAST


def to_latin(text: str) -> str:
    """The same words in Latin letters.

    A consonant carries an "a" unless a vowel sign says otherwise, and the last
    one of a word carries none, which is how Hindi is actually said: नोटपैड is
    notapaid and not notapaida.
    """
    source = text or ""
    out: List[str] = []
    index = 0
    length = len(source)
    while index < length:
        char = source[index]
        if char == VIRAMA:
            index += 1
            continue
        if char in CONSONANTS:
            out.append(CONSONANTS[char])
            index += 1
            while index < length and source[index] == NUKTA:
                index += 1
            vowel_given = False
            if index < length and source[index] == VIRAMA:
                index += 1
                vowel_given = True
            elif index < length and source[index] in MATRAS:
                out.append(MATRAS[source[index]])
                index += 1
                vowel_given = True
            if not vowel_given and index < length and _is_letter(source[index]):
                out.append("a")
            continue
        if char in INDEPENDENT_VOWELS:
            out.append(INDEPENDENT_VOWELS[char])
            index += 1
            continue
        if char in MATRAS:
            out.append(MATRAS[char])
            index += 1
            continue
        if char in SIGNS:
            out.append(SIGNS[char])
            index += 1
            continue
        if char in DIGITS:
            out.append(DIGITS[char])
            index += 1
            continue
        if char.isspace() or char in PUNCTUATION:
            out.append(char)
            index += 1
            continue
        # The danda, and anything else: a gap between words.
        out.append(" ")
        index += 1
    return " ".join("".join(out).split())


def key(word: str) -> str:
    """How a word sounds, so two spellings of it can be compared.

    notepad and नोटपैड's notapaid come out the same, and so do kholo and khol.
    """
    letters = "".join(ch for ch in (word or "").lower() if "a" <= ch <= "z")
    for pair, single in SOUND_ALIKE:
        letters = letters.replace(pair, single)
    squeezed: List[str] = []
    for char in letters:
        if squeezed and squeezed[-1] == char:
            continue
        squeezed.append(char)
    letters = "".join(squeezed)
    if not letters:
        return ""
    # A y in the middle is a vowel sound Hindi speakers write either way:
    # यूट्यूब is yootyoob, and youtube is the same word.
    letters = letters[0] + letters[1:].replace("y", "")
    start = letters[0]
    rest = "".join(ch for ch in letters[1:] if ch not in VOWELS)
    return (start + rest)[:12]


def key2(word: str) -> str:
    """A looser sound, for the letters Hindi speakers swap.

    क्रोम comes back as krom and the app knows chrome; k and c, v and w, j and z
    and p and f are the same sound in an Indian mouth. Only ever used as a
    second try, so a word that already matched exactly is never re-read.
    """
    loosened = key(word)
    for pair in (("k", "c"), ("v", "w"), ("z", "j"), ("f", "p"), ("b", "p")):
        loosened = loosened.replace(pair[0], pair[1])
    return loosened


def _exact_words() -> Dict[str, str]:
    found: Dict[str, str] = {}
    for english, spellings in COMMAND_WORDS.items():
        for spelling in spellings:
            found.setdefault(spelling, english)
    return found


def _sound_words() -> Dict[str, str]:
    found: Dict[str, str] = {}
    for english, spellings in COMMAND_WORDS.items():
        for spelling in spellings:
            found.setdefault(key(spelling), english)
    return found


EXACT = _exact_words()
BY_SOUND = _sound_words()
#: Only the exact spelling of a filler is dropped. Matching those by sound
#: would drop real words that happen to sound alike, and a dropped word is a
#: command that quietly loses half of itself.
FILLER_WORDS = frozenset(FILLER)


def _bare(word: str) -> str:
    """The word without the punctuation around it."""
    return (word or "").strip(PUNCTUATION)


def _tail(word: str) -> str:
    """The punctuation that came after the word, so it can be put back."""
    bare = _bare(word)
    if not bare:
        return ""
    return word[word.find(bare) + len(bare):]


def gloss(latin: str) -> str:
    """The Hindi words replaced by the English word for the same thing."""
    words: List[str] = []
    for word in (latin or "").split():
        bare = _bare(word)
        tail = _tail(word)
        low = bare.lower()
        if not low:
            continue
        if low in FILLER_WORDS:
            continue
        english = EXACT.get(low) or BY_SOUND.get(key(low))
        words.append((english or bare) + tail)
    return " ".join(words)


def _verb_first(words: Sequence[str]) -> List[str]:
    """Hindi says "notepad open" and the app reads "open notepad"."""
    for position, word in enumerate(words):
        if _bare(word).lower() in VERBS:
            if position == 0:
                return list(words)
            moved = list(words)
            verb = moved.pop(position)
            moved.insert(0, verb)
            return moved
    return list(words)


def _without_repeats(words: Sequence[str]) -> List[str]:
    """The same word said twice is one word: "notepad open, open" is "open notepad"."""
    out: List[str] = []
    seen = set()
    for word in words:
        low = _bare(word).lower()
        if low and low in seen:
            continue
        if low:
            seen.add(low)
        out.append(word)
    return out


def _snap(words: Sequence[str], vocabulary: Iterable[str]) -> List[str]:
    """A word it heard in Hindi letters, matched to the command it sounds like.

    Only when exactly one known word sounds like it: two candidates is a guess,
    and a guess here runs the wrong command.
    """
    known = {str(name).strip().lower() for name in vocabulary if str(name).strip()}
    if not known:
        return list(words)
    by_sound: Dict[str, List[str]] = {}
    by_loose: Dict[str, List[str]] = {}
    for name in known:
        by_sound.setdefault(key(name), []).append(name)
        by_loose.setdefault(key2(name), []).append(name)
    out: List[str] = []
    for word in words:
        bare = _bare(word)
        low = bare.lower()
        tail = _tail(word)
        if not low or low in known or len(low) < 3:
            out.append(word)
            continue
        candidates = by_sound.get(key(low), [])
        if not candidates:
            candidates = by_loose.get(key2(low), [])
        out.append((candidates[0] if len(candidates) == 1 else bare) + tail)
    return out


def to_command_text(text: str, vocabulary: Iterable[str] = ()) -> str:
    """The words as the app reads them, or the words unchanged.

    Anything that is not written in Devanagari is returned exactly as it came
    in, so a line that was already English takes the same path it always did.
    """
    line = " ".join((text or "").split())
    if not line:
        return line
    written_in_hindi = has_devanagari(line)
    if written_in_hindi:
        line = " ".join(gloss(to_latin(line)).split())
    if vocabulary:
        # Matched to the app's own words before the sentence is put in order,
        # because matching can turn a word into a verb that belongs at the front.
        line = " ".join(_snap(line.split(), vocabulary))
    if written_in_hindi:
        line = " ".join(_without_repeats(_verb_first(line.split())))
    return line
