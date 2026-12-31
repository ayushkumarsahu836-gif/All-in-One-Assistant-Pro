"""The correction between hearing a phrase and doing it.

The microphone is not the problem: it hears him, and the recogniser writes down
something very close to what he said. What goes wrong is the last step - the
words are taken literally, so a word written slightly wrong becomes a command
nobody has, and he gets no answer at all.

This is the layer that sits in between. It takes the words as heard and puts
right the parts of them that name something the app actually knows: a command,
a program, a folder, a name he has added. Everything else in the sentence is
left exactly as it was.

Three rules decide what it may do, and they are the whole design.

**It only touches what it knows.** A word is changed only when exactly one known
word it could be - one command, one program name, one folder - is the better
reading of it. Two candidates is not a correction, it is a guess, and a guess
here runs the wrong command.

**It never edits his own words.** Dictation is his text, mis-hearings included,
so the caller turns this off for dictation and this file has nothing to say about
it. Even in a command, a word that is already a known word is never rewritten,
and nothing shorter than three letters is touched: "no" is not a misspelling of
"now".

**When it is not sure, it says so instead of acting.** An ambiguous word is left
alone and reported, and the caller asks one short question - the phrase is read
back and nothing runs until he says yes. It never quietly runs a different
command from the one he meant.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

from . import vocabulary

#: The few words that carry a command and must never be rewritten into a name,
#: even when a name is one letter away. They are the shape of the sentence.
SENTENCE_WORDS = frozenset({
    "a", "about", "all", "and", "are", "at", "back", "be", "by", "can", "do",
    "for", "from", "get", "go", "have", "how", "i", "in", "is", "it", "just",
    "list", "me", "more", "my", "no", "not", "of", "off", "on", "or", "out",
    "please", "say", "set", "show", "that", "the", "this", "to", "up", "what",
    "when", "where", "which", "who", "why", "with", "yes", "you", "your",
})


@dataclass
class Correction:
    """What the correction layer did, and what it could not decide."""

    text: str = ""
    #: (heard, taken as) for every word it put right.
    changes: List[Tuple[str, str]] = field(default_factory=list)
    #: (heard, the names it could have been) for every word it would not decide.
    uncertain: List[Tuple[str, List[str]]] = field(default_factory=list)
    #: True when the words already read as a command, so nothing needed doing.
    clean: bool = False

    @property
    def ok(self) -> bool:
        return bool((self.text or "").strip())

    @property
    def sure(self) -> bool:
        """Whether it is safe to act on this without asking him first."""
        return not self.uncertain

    def announcement(self) -> str:
        """One short sentence naming what it took a word to be, or nothing.

        Said when a word was put right, so he hears which command ran instead of
        having to work it out from the answer.
        """
        if not self.changes:
            return ""
        heard, taken = self.changes[0]
        if len(self.changes) == 1:
            return "I heard \"" + heard + "\" and took it as " + taken + "."
        return ("I heard \"" + heard + "\" and took it as " + taken + ", and put right "
                + str(len(self.changes) - 1) + " more word"
                + ("" if len(self.changes) == 2 else "s") + " with it.")


#: Read once per number of commands. A phrase is not the place to walk the whole
#: registry, and the registry only changes when a command is added.
_COMMAND_WORDS: Tuple[int, List[str]] = (-1, [])


def command_words() -> List[str]:
    """Every word that names a command: its name and the other names for it."""
    global _COMMAND_WORDS
    try:
        from .registry import registry

        if _COMMAND_WORDS[0] == len(registry):
            return list(_COMMAND_WORDS[1])
        found: List[str] = []
        for command in registry.all():
            if getattr(command, "category", "") == "test":
                continue
            found.append(command.name)
            found.extend(command.aliases)
        words = sorted({word for word in found if word})
        _COMMAND_WORDS = (len(registry), words)
        return list(words)
    except Exception:
        return []


def _known_names(config=None) -> List[str]:
    """Every name the app knows: programs, folders, screen readers, his own."""
    return vocabulary.words(config)


def _candidates(word: str, choices: Sequence[str]) -> List[str]:
    """Every choice this word could be, by spelling or by sound."""
    return vocabulary.candidates(word, choices)


def _starts_a_name(word: str, names: Sequence[str]) -> bool:
    """Whether this word is the first word of a name longer than one word.

    "File" in "File Explorer", "Google" in "Google Chrome". Without this, the
    command "files" is one letter from "file" and the app would break a program
    name in half to reach a command he did not say.
    """
    low = (word or "").lower()
    if not low:
        return False
    return any(name.lower().startswith(low + " ") for name in names)


def correct(text: str, config=None, names: Optional[Sequence[str]] = None,
            commands: Optional[Sequence[str]] = None) -> Correction:
    """The words as heard, with the words the app knows put right.

    Names first, because a program name is the thing most often written wrong
    and the thing the sentence is about. Then command words, for the other way
    round: "timres" is not a name, it is a command with a letter swapped.
    """
    line = " ".join((text or "").split())
    if not line:
        return Correction(text="", clean=False)
    try:
        from . import hinglish

        if hinglish.has_devanagari(line):
            # Hindi letters are read by hinglish, which knows how Hindi is
            # written. Rewriting them here would only make a mess of them.
            return Correction(text=line, clean=True)
    except Exception:
        pass

    known_names = list(names) if names is not None else _known_names(config)
    known_commands = list(commands) if commands is not None else command_words()

    repaired, changes = vocabulary.repair(line, known_names)
    result = Correction(text=repaired, changes=list(changes))

    # A command word is only repaired in a sentence that is a command. "the door
    # is open" is a sentence about a door, and rewriting "door" because a
    # command called "dir" is one letter away would be the app editing his
    # words. The test is the first word: a command, or a near miss of one.
    words_in = repaired.split()
    first = words_in[0].strip(vocabulary.PUNCTUATION).lower() if words_in else ""
    commandish = (first in {word.lower() for word in known_commands}
                  or (first not in SENTENCE_WORDS and first not in vocabulary.KEEP
                      and len(_candidates(first, known_commands)) >= 1))
    out: List[str] = []
    if not commandish:
        words_in = []
    for word in words_in:
        bare = word.strip(vocabulary.PUNCTUATION)
        low = bare.lower()
        tail = word[len(word.rstrip(vocabulary.PUNCTUATION)):]
        if (not bare or len(low) < vocabulary.SHORTEST or low in SENTENCE_WORDS
                or low in vocabulary.KEEP
                or vocabulary.canonical(bare, known_names)
                or _starts_a_name(low, known_names)
                or low in {name.lower() for name in known_commands}):
            out.append(word)
            continue
        found = _candidates(low, known_commands)
        if len(found) == 1:
            out.append(found[0] + tail)
            result.changes.append((bare, found[0]))
            continue
        if len(found) > 1:
            result.uncertain.append((bare, found))
        out.append(word)
    result.text = " ".join(out) if out else repaired

    # A name that could be two names is the same problem: reported, not guessed.
    for word in result.text.split():
        bare = word.strip(vocabulary.PUNCTUATION)
        if len(bare) < vocabulary.SHORTEST:
            continue
        if vocabulary.canonical(bare, known_names):
            continue
        found = _candidates(bare, known_names)
        if len(found) > 1 and not any(bare == heard for heard, _ in result.uncertain):
            result.uncertain.append((bare, found))

    result.clean = not result.changes and not result.uncertain
    return result
