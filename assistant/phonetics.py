"""The words put right by sound and by order, in any script.

Hindi does not spell English the way English does. He says "close" and the ear
writes kloj, klos or क्लोज़; he says "weather" and it writes vedar; he says
"open notepad" and the verb lands at the end, because that is where Hindi puts
it. None of that is a mis-hearing to be corrected letter by letter. It is the
same word in another spelling, and the way to see that is to compare the sound
and throw the letters away.

So every word here is reduced to the consonants that carry it - the vowels, the
h, w, y and v glide away, and letters made in the same part of the mouth are
folded together. kloj and close come out the same. vedar and weather come out
the same. poj and pause come out the same. Once they are the same, the app can
match them against the commands and the names it already knows, and it still
applies the rule it has always applied: one candidate is a correction, two
candidates is a question, and nothing is guessed.

Three things this file adds to what ``hinglish`` already did:

* it matches **commands** by sound, not only names, which is what turns kloj
  into close and vedar into weather;
* it knows a **command word in his own script** - क्लोज़, प्ले, पॉज़, वेदर,
  खोलो - before any transliteration has a chance to mangle it;
* it reads **word order**: a verb at the end of the sentence is moved to the
  front, and the "करो" that follows it is dropped, so "तिमर सेट करो" becomes
  "set timer" rather than "timer set".

Nothing here decides what a sentence means. A word it cannot place is left
exactly as it was, so the sentence still reaches the ordinary parser and then
the model, instead of being quietly turned into a different command.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

from . import hinglish

#: Letters that are said in the same part of the mouth, folded to one mark. The
#: order matters: the two-letter forms are replaced before the single letters.
_FOLD = (
    ("chh", "c"), ("kh", "k"), ("gh", "g"), ("ch", "c"), ("jh", "j"),
    ("th", "t"), ("dh", "d"), ("ph", "f"), ("bh", "b"), ("sh", "s"),
    ("zh", "j"), ("ks", "x"), ("ng", "n"), ("ck", "k"),
)

#: What each letter becomes in the key. Vowels and the glides h, w, y and v are
#: dropped: they carry the tune of a word, not the word.
_MARK = {
    "b": "P", "p": "P", "f": "P",
    "t": "T", "d": "T", "s": "S", "z": "S", "j": "J", "c": "K", "x": "K",
    "k": "K", "g": "K", "q": "K",
    "m": "N", "n": "N",
    "r": "R", "l": "R",
}

#: The coarser key, for when the finer one is too strict: s, z, j and t are all
#: made near the front of the mouth, and a recogniser writing one for another is
#: the same word said slightly differently.
_COARSE = {"S": "T", "J": "T"}

VOWELS = "aeiou"

#: Words that mean "do" and carry no command of their own: the करो that follows
#: a Hindi verb, and the please that a recogniser puts in front of one.
AUXILIARIES = frozenset({
    "करो", "कर", "करना", "कीजिए", "करिए", "दो", "दीजिए", "जाओ", "हो", "है",
    "karo", "kar", "karna", "kijiye", "kariye", "dijiye", "jao", "hai",
    "please", "pls", "now", "zara", "ज़रा", "थोड़ा", "thoda",
})

#: What a command word is called in his language, and in the Latin spelling a
#: recogniser writes for it. Everything here is one word for one command; the
#: English word itself is left to the command list.
VERB_WORDS: Dict[str, str] = {
    # open
    "खोलो": "open", "खोल": "open", "खोलिए": "open", "खोलना": "open",
    "ओपन": "open", "चालू": "open", "शुरू": "open", "उठाओ": "open",
    "kholo": "open", "khol": "open", "kholiye": "open", "kholna": "open",
    "chalu": "open", "shuru": "open", "uthao": "open",
    # close
    "बंद": "close", "क्लोज़": "close", "क्लोज": "close", "क्लोस": "close",
    "बन्द": "close", "बंद करो": "close",
    "band": "close", "kloj": "close", "klos": "close", "kloz": "close",
    "bandkaro": "close",
    # play
    "प्ले": "play", "चलाओ": "play", "बजाओ": "play", "सुनाओ": "play",
    "ple": "play", "chalao": "play", "bajao": "play", "sunao": "play",
    # pause
    "पॉज़": "pause", "पोज़": "pause", "पॉज": "pause", "रोको": "pause",
    "poj": "pause", "poz": "pause", "roko": "pause", "ruko": "pause",
    # stop
    "स्टॉप": "stop", "रुको": "stop", "rok": "stop", "stop": "stop",
    # search
    "सर्च": "search", "खोजो": "search", "खोज": "search", "ढूंढो": "search",
    "search": "search", "khojo": "search", "khoj": "search", "dhoondo": "search",
    # set
    "सेट": "set", "लगाओ": "set", "सेट करो": "set",
    "set": "set", "lagao": "set", "timar": "timer", "टाइमर": "timer",
    # the rest of the verbs the app has
    "लिखो": "write", "likho": "write", "पढ़ो": "read", "padho": "read",
    "मदद": "help", "madad": "help", "बढ़ाओ": "increase", "badhao": "increase",
    "घटाओ": "decrease", "ghatao": "decrease", "अगला": "next", "agla": "next",
    "पिछला": "previous", "pichla": "previous", "हटाओ": "delete",
    "hatao": "delete", "सेव": "save", "save": "save", "दोहराओ": "repeat",
    "dohrao": "repeat", "रीस्टार्ट": "restart", "restart": "restart",
    # weather, as the thing people say rather than a command
    "वेदर": "weather", "मौसम": "weather", "vedar": "weather",
    "mausam": "weather", "weather": "weather",
}

#: The spellings a recogniser writes for the names he uses most, and the name
#: each of them is. This is the list that stops "Excel" turning into something
#: else: the sound key alone cannot tell excel from eksal from एक्सेल, and these
#: are words said every day, so they are written down once.
SPELLINGS: Dict[str, str] = {
    "excel": "Excel", "eksel": "Excel", "eksal": "Excel", "exel": "Excel",
    "एक्सेल": "Excel", "एक्सल": "Excel", "एक्सल.": "Excel",
    "word": "Word", "vard": "Word", "वर्ड": "Word", "वर्ड.": "Word",
    "powerpoint": "PowerPoint", "power point": "PowerPoint",
    "pavarpoint": "PowerPoint", "पावरपॉइंट": "PowerPoint",
    "पावर पॉइंट": "PowerPoint",
    "notepad": "Notepad", "note pad": "Notepad", "notapad": "Notepad",
    "नोटपैड": "Notepad", "नोट पैड": "Notepad", "नोटपॅड": "Notepad",
    "file explorer": "File Explorer", "फाइल एक्सप्लोरर": "File Explorer",
    "फाइल": "File Explorer", "फ़ाइल": "File Explorer", "explorer": "File Explorer",
    "एक्सप्लोरर": "File Explorer", "eksaplorar": "File Explorer",
    "eksaplora": "File Explorer", "eksplorar": "File Explorer",
    "फाइल एक्सप्लोरर.": "File Explorer", "eksaplorar": "File Explorer",
    "file eksaplorar": "File Explorer",
    "nvda": "NVDA", "एनवीडीए": "NVDA", "एन वी डी ए": "NVDA",
    "n v d a": "NVDA", "nvda screen reader": "NVDA",
    "unigram": "Unigram", "यूनिग्राम": "Unigram", "unigram.": "Unigram",
    "chrome": "Google Chrome", "क्रोम": "Google Chrome",
    "edge": "Microsoft Edge", "एज": "Microsoft Edge",
    "whatsapp": "WhatsApp", "व्हाट्सएप": "WhatsApp",
}

#: The verbs that carry a command, as opposed to a command whose name is a
#: thing: "timer" and "weather" are commands, but in "तिमर सेट करो" the verb is
#: सेट (set) and the timer is what it is done to.
STRONG_VERBS = frozenset({
    "open", "close", "play", "pause", "stop", "search", "set", "write", "read",
    "delete", "save", "restart", "increase", "decrease", "next", "previous",
    "help", "repeat", "start", "run",
})

#: Punctuation a recogniser puts on the end of a word.
PUNCTUATION = ".,!?;:\"'()[]{}।॥"


def _bare(word: str) -> str:
    return (word or "").strip().strip(PUNCTUATION).strip()


def _tail(word: str) -> str:
    text = (word or "").strip()
    return text[len(text.rstrip(PUNCTUATION)):]


def latin(word: str) -> str:
    """The word in Latin letters, whatever script it was written in."""
    text = word or ""
    try:
        if hinglish.has_devanagari(text):
            return hinglish.to_latin(text)
    except Exception:
        return text
    return text


def _marks(text: str) -> List[str]:
    folded = (text or "").lower()
    for pair, one in _FOLD:
        folded = folded.replace(pair, one)
    marks: List[str] = []
    for char in folded:
        mark = _MARK.get(char)
        if mark and (not marks or marks[-1] != mark):
            marks.append(mark)
    return marks


def key(word: str) -> str:
    """The consonants of a word, folded, in the finer of the two forms."""
    return "".join(_marks(latin(_bare(word))))


def key2(word: str) -> str:
    """The same, folded further: s, z, j and t become one mark."""
    return "".join(_COARSE.get(mark, mark) for mark in _marks(latin(_bare(word))))


def _spelling(word: str) -> str:
    """The name a written-down spelling belongs to, or nothing."""
    bare = _bare(word).lower()
    if not bare:
        return ""
    if bare in SPELLINGS:
        return SPELLINGS[bare]
    return ""


def _same(heard: str, known: str) -> bool:
    """Whether two words are the same word said a little differently."""
    first, second = key(heard), key(known)
    if first and first == second:
        return True
    first, second = key2(heard), key2(known)
    return bool(first) and first == second


def _sound_same(heard: str, known: str) -> bool:
    """Whether two words are the same by sound, and long enough to be sure.

    A two-mark key is not evidence. "पेन" (pen) and "open" reduce to the same two
    marks, and matching them would turn "वो पेन एन पी" into a command it never
    was. Three marks and the same first sound is evidence; anything shorter is
    left alone and reaches the model or the read-back instead.
    """
    first, second = key2(heard), key2(known)
    if len(first) < 3 or len(second) < 3:
        return False
    if first[0] != second[0]:
        return False
    if abs(len(first) - len(second)) > 1:
        return False
    if first == second:
        return True
    return key(heard) == key(known)


def _starts(heard: str, known: str) -> bool:
    """Whether what was heard is the beginning of the name.

    "note" is how a phrase engine writes the first half of Notepad, and "file
    eksa" is how it writes the first half of File Explorer. Only used for the
    thing after an opening word, where a name is what is expected.
    """
    first, second = key2(heard), key2(known)
    return bool(first) and len(first) >= 3 and second.startswith(first)


@dataclass
class Reading:
    """What the words were taken to be, and what could not be decided."""

    text: str = ""
    #: (heard, taken as) for each word put right.
    changes: List[Tuple[str, str]] = field(default_factory=list)
    #: (heard, the things it could have been) for each word left alone.
    uncertain: List[Tuple[str, List[str]]] = field(default_factory=list)
    #: True when the only way to read it was to supply a command word that was
    #: not said: a bare program name. The caller says so before acting.
    supplied_verb: bool = False

    @property
    def ok(self) -> bool:
        return bool(self.text.strip())


def _one(word: str, choices: Sequence[str], starts: bool = False) -> List[str]:
    """Every choice this word could be, by spelling, by sound, or by its start."""
    bare = _bare(word)
    if not bare:
        return []
    spelled = _spelling(bare)
    if spelled and spelled in choices:
        return [spelled]
    if spelled:
        return [spelled]
    for choice in choices:
        if choice.lower() == bare.lower():
            return [choice]
    # A word the phrase engine wrote the first half of: "note" for Notepad,
    # "expa" for File Explorer. The letters agree at the start, which is more
    # than any sound key can say, so it is checked before the keys are.
    if len(bare) >= 3:
        literal = [choice for choice in choices if len(choice.split()) == 1
                   and choice.lower().startswith(bare.lower())]
        if literal:
            return sorted(set(literal))
    found = [choice for choice in choices if len(choice.split()) == 1
             and _sound_same(bare, choice)]
    if found:
        return sorted(set(found))
    if starts:
        found = [choice for choice in choices if len(choice.split()) == 1
                 and _starts(bare, choice)]
    return sorted(set(found))


def _verb_of(word: str, commands: Sequence[str]) -> str:
    """The command this word is, in his language or in a recogniser's spelling."""
    bare = _bare(word)
    if not bare:
        return ""
    low = bare.lower()
    for spelling in (bare, low, latin(bare).lower()):
        if spelling in VERB_WORDS:
            return VERB_WORDS[spelling]
    for command in commands:
        if command.lower() == low:
            return command
    # By sound, only against the words that are verbs. "tomorrow" reduces to the
    # same marks as "timer", and a sentence must never be turned into a command
    # because a noun happened to sound like one.
    found = [command for command in commands
             if len(command.split()) == 1 and command in STRONG_VERBS
             and _sound_same(bare, command)]
    return found[0] if len(found) == 1 else ""


def _replace_phrases(words: List[str], known: Sequence[str]) -> Tuple[List[str], List[Tuple[str, str]]]:
    """Two-word spellings put back together: "file eksaplorar" is File Explorer.

    Done before anything else, because the parts mean nothing on their own and a
    phrase engine writes the name in pieces.
    """
    changes: List[Tuple[str, str]] = []
    phrases = sorted((phrase for phrase in SPELLINGS if " " in phrase),
                     key=len, reverse=True)
    index = 0
    while index < len(words):
        matched = ""
        for phrase in phrases:
            length = len(phrase.split())
            window = " ".join(_bare(word).lower() for word in words[index:index + length])
            if window == phrase:
                matched = SPELLINGS[phrase]
                words[index:index + length] = [matched]
                changes.append((window, matched))
                break
        index += 1
    return words, changes


def is_verb(word: str, commands: Sequence[str]) -> bool:
    """Whether this word is a verb that carries a sentence, not a command name.

    "timer" is a command, but it is a thing; "set" is what is done to it. Only a
    verb can move to the front of a sentence, and only a verb can make a phrase
    count as verb-final. Without that distinction "remind me to call the bank
    tomorrow" was read as a command, because tomorrow reduces to the same marks
    as timer.
    """
    return verb_of(word, commands) in STRONG_VERBS


def verb_of(word: str, commands: Sequence[str]) -> str:
    """The command this word is, in his language, his spelling or by its sound."""
    return _verb_of(word, commands)


def resolve(text: str, commands: Sequence[str], names: Sequence[str]) -> Reading:
    """The phrase as a command, read by sound and by word order.

    Returns the phrase rewritten only where a word was recognised as something
    the app already knows. Everything else is left exactly as it came in.
    """
    words = [word for word in (text or "").split() if word.strip()]
    if not words:
        return Reading(text="")
    result = Reading(text=" ".join(words))

    words, phrase_changes = _replace_phrases(list(words), names)
    result.changes.extend(phrase_changes)

    # 1. Auxiliaries go: the करो after a Hindi verb carries no command.
    kept: List[str] = []
    for word in words:
        bare = _bare(word)
        if bare and (bare in AUXILIARIES or bare.lower() in AUXILIARIES):
            result.changes.append((bare, ""))
            continue
        kept.append(word)
    if not kept:
        kept = words
    words = kept

    # 2. Each word: a known name by spelling first, then a verb. A verb from his
    # own language, or one of the action words, is "strong": it is what the
    # sentence does. A command whose name is a thing - timer, weather - is not.
    verbs: List[Tuple[int, str, bool]] = []
    out: List[str] = []
    known_low = {name.lower() for name in names}
    for position, word in enumerate(words):
        bare = _bare(word)
        if bare.lower() in known_low:
            # Already the name, in the right letters: nothing to do to it.
            out.append(word)
            continue
        spelled = _spelling(bare)
        if spelled and spelled in names:
            out.append(spelled + _tail(word))
            if spelled != bare:
                result.changes.append((bare, spelled))
            continue
        verb = _verb_of(bare, commands)
        if verb:
            verbs.append((position, verb, verb in STRONG_VERBS))
            out.append(verb + _tail(word))
            if verb != bare:
                result.changes.append((bare, verb))
            continue
        out.append(word)

    # 3. Word order: the verb that carries the sentence goes to the front, and
    # it is the last strong one, because Hindi puts the verb last. That is what
    # turns "तिमर सेट करो" into "set timer" and "read note open" into
    # "open notepad".
    if verbs:
        strong = [item for item in verbs if item[2]]
        chosen = (strong or verbs)[-1]
        # A command word left in front of the verb is the artifact of a phrase
        # engine hearing one word twice: "read note open" is "open notepad".
        # It is dropped before the verb moves, so the verb itself is never the
        # word that goes.
        while chosen[0] > 0 and len(out) > 1:
            head = _bare(out[0])
            if not (head.lower() in {command.lower() for command in commands}
                    or head.lower() in STRONG_VERBS or head in VERB_WORDS
                    or latin(head).lower() in VERB_WORDS):
                break
            rest = _bare(out[1])
            if rest and len(_one(rest, names, starts=True)) == 1:
                out.pop(0)
                chosen = (chosen[0] - 1, chosen[1], chosen[2])
                continue
            break
        if chosen[0] != 0:
            out = [out[chosen[0]]] + out[:chosen[0]] + out[chosen[0] + 1:]

    # 4. The thing after the verb is the target, and it is a name if it can be.
    if out and verbs:
        target = _bare(" ".join(out[1:]))
        if target:
            found = _one(target, names, starts=True)
            if len(found) == 1:
                if target.lower() != found[0].lower():
                    out = [out[0], found[0]]
                    result.changes.append((target, found[0]))
            elif len(found) > 1:
                result.uncertain.append((target, found))

    # 5. No verb at all, and what is left is a program the app knows: the only
    # thing that can be done with a program name is open it. It is said out loud
    # before it happens, never done quietly.
    if not verbs:
        candidates = [" ".join(out)]
        if len(out) > 1:
            candidates.append(" ".join(out[1:]))
            candidates.append(" ".join(out[-2:]))
            candidates.append(out[-1])
        for candidate in candidates:
            found = _one(_bare(candidate), names)
            if len(found) == 1:
                out = ["open", found[0]]
                result.changes.append((_bare(candidate), "open " + found[0]))
                result.supplied_verb = True
                break
            if len(found) > 1:
                result.uncertain.append((_bare(candidate), found))
                break

    result.text = " ".join(word for word in out if word.strip())
    return result
