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

import time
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
    #: True when the only reading was to supply the command word itself, as with
    #: a bare program name. The caller says so before acting on it.
    supplied_verb: bool = False
    #: One plain sentence about the model, said once, when the provider he chose
    #: has been closed or has never been reachable. Empty on every ordinary
    #: phrase, so nothing new is said when nothing is wrong.
    notice: str = ""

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

    def spoken_announcement(self) -> str:
        """The line to say out loud: the same one is not said twice in a row.

        When he says the same thing again the words are already right in his head,
        and repeating the line would only be noise on top of the answer.
        """
        global _LAST_SAID
        words = self.announcement()
        if not words:
            return ""
        heard, taken = self.changes[0]
        now = time.monotonic()
        repeat = (_LAST_SAID[0].lower() == heard.lower()
                  and _LAST_SAID[1].lower() == taken.lower()
                  and now - _LAST_SAID[2] < REPEAT_SECONDS)
        _LAST_SAID = (heard, taken, now)
        return "" if repeat else words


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


#: How long the model may take before the phrase is treated as doubtful. Short
#: on purpose: a phrase is already a few seconds, and a correction that makes
#: every command slower is worse than the mis-hearing it fixes.
MODEL_TIMEOUT = 1.5

#: After the model fails once - no network, no key, a provider that is down - it
#: is left alone for this long, so the offline machine costs one slow phrase and
#: then behaves exactly as it did before the model existed.
MODEL_REST = 600.0
_MODEL_OFF_UNTIL = 0.0

#: The last correction announced, and when, so the same line is not said again
#: and again when he repeats himself.
_LAST_SAID: Tuple[str, str, float] = ("", "", 0.0)
REPEAT_SECONDS = 20.0


#: What went wrong with the model, said once and then never again. A provider
#: that was closed is not a hearing problem, so it must not be reported as one -
#: but it must be reported, once, in words he can act on, or he finds out months
#: later that the model he thinks he has has never answered.
_PROBLEM = ""
_PROBLEM_SAID = False


def _remember_problem(exc: BaseException) -> None:
    global _PROBLEM
    text = str(exc or "").strip()
    if text:
        _PROBLEM = text


def take_problem() -> str:
    """The model's problem, once: the first phrase after it happened says it."""
    global _PROBLEM, _PROBLEM_SAID
    if _PROBLEM and not _PROBLEM_SAID:
        _PROBLEM_SAID = True
        return _PROBLEM
    return ""


def model_available(config) -> bool:
    """Whether a model is set up at all. Nothing is attempted when it is not."""
    if config is None:
        return False
    try:
        from . import ai

        return ai.usable(config)
    except Exception:
        return False


#: Set once a call has actually worked. Until then the machine may be offline,
#: and a quick look at the route costs far less than waiting for a request to
#: time out. After one good answer the model is trusted and asked directly.
_MODEL_TRUSTED = False
PROBE_SECONDS = 0.25


def _route_is_open(config) -> bool:
    """Whether there is any point sending a request at all. Costs a quarter second.

    Only asked while the model has never answered. A machine with no network
    fails this immediately instead of paying the full timeout on a phrase.
    """
    try:
        import socket
        from urllib.parse import urlsplit

        from . import ai

        parts = urlsplit(ai.base_url_of(config) or "")
        if not parts.hostname:
            return False
        port = parts.port or (443 if parts.scheme == "https" else 80)
        with socket.create_connection((parts.hostname, port), timeout=PROBE_SECONDS):
            return True
    except Exception:
        return False


def _model_is_resting(now: Optional[float] = None) -> bool:
    moment = time.monotonic() if now is None else now
    return moment < _MODEL_OFF_UNTIL


def _rest_the_model(seconds: float = MODEL_REST) -> None:
    global _MODEL_OFF_UNTIL
    _MODEL_OFF_UNTIL = time.monotonic() + max(0.0, seconds)


def ask_the_model(text: str, options: Sequence[str], config) -> str:
    """Which of these did he mean? One word back, or nothing.

    The question is closed on purpose: the model is never asked to write the
    command, only to choose one of the words the app already knows. An answer
    outside that list is thrown away, so a model cannot invent a command.
    """
    if not options or not model_available(config):
        return ""
    global _MODEL_TRUSTED
    if _model_is_resting():
        return ""
    if not _MODEL_TRUSTED and not _route_is_open(config):
        # Offline, or the provider cannot be reached at all: leave the model
        # alone for a while rather than make every phrase wait for a timeout.
        _rest_the_model()
        return ""
    try:
        from . import ai

        listing = "\n".join("- " + option for option in options)
        question = ("The speaker said: " + text + "\n"
                    "Which of these did they mean? Answer with exactly one line, one of "
                    "the words below, or the single word none.\n" + listing)
        answer = ai.ask(question, config, timeout=MODEL_TIMEOUT)
        _MODEL_TRUSTED = True
    except Exception as exc:
        # No network, no key, a provider that is down, or too slow: the model is
        # left alone for a while and the app carries on with the rules. A
        # network problem is not a hearing problem, so nothing is said about
        # most of them. A provider that has been closed is different: it is said
        # once, plainly, because it will never come back on its own.
        _remember_problem(exc)
        _rest_the_model()
        return ""
    chosen = " ".join((answer or "").strip().strip('".').split()).lower()
    if not chosen or chosen in ("none", "no", "nothing"):
        return ""
    for option in options:
        if option.lower() == chosen:
            return option
    return ""


def correct(text: str, config=None, names: Optional[Sequence[str]] = None,
            commands: Optional[Sequence[str]] = None,
            use_model: bool = False) -> Correction:
    """The words as heard, with the words the app knows put right.

    Names first, because a program name is the thing most often written wrong
    and the thing the sentence is about. Then command words, for the other way
    round: "timres" is not a name, it is a command with a letter swapped.
    """
    line = " ".join((text or "").split())
    if not line:
        return Correction(text="", clean=False)

    known_names = list(names) if names is not None else _known_names(config)
    known_commands = list(commands) if commands is not None else command_words()

    try:
        from . import hinglish, phonetics

        if hinglish.has_devanagari(line):
            # Hindi letters are read by phonetics, which knows a command word in
            # his own script (क्लोज़, खोलो, वेदर) and compares the rest by sound.
            # A word it cannot place is left exactly as it was, so the sentence
            # still reaches the ordinary parser rather than being rewritten.
            reading = phonetics.resolve(line, known_commands, known_names)
            return Correction(text=reading.text or line,
                              changes=list(reading.changes),
                              uncertain=list(reading.uncertain),
                              supplied_verb=reading.supplied_verb,
                              clean=not reading.changes and not reading.uncertain)
    except Exception:
        pass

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
    if not commandish and first:
        # A command word in his own language, or one written by sound (kloj),
        # is a command too, even though no spelling rule can see it.
        try:
            from . import phonetics

            commandish = (bool(phonetics.is_verb(first, known_commands))
                          or first in phonetics.STRONG_VERBS)
        except Exception:
            commandish = False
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

    # The words the spelling rules could not reach, read by sound and by word
    # order instead: kloj is close, vedar is weather, and a verb at the end of
    # the sentence belongs at the front. Only run when the phrase has no command
    # word in it yet, so a phrase that already works is never touched.
    try:
        from . import phonetics

        words_low = [word.strip(vocabulary.PUNCTUATION).lower()
                     for word in result.text.split()]
        known_low = {command.lower() for command in known_commands}
        # Two shapes only. Either no word of it is a command yet (kloj, vedar,
        # file eksaplorar), or a verb is sitting behind the words it acts on,
        # which is where Hindi puts it (timar set, read note open). Anything
        # else already reads as a command and is left to the rules above.
        verb_behind = any(phonetics.is_verb(word, known_commands)
                          for word in words_low[1:])
        if commandish and len(result.text.split()) <= 8 and (
                not any(word in known_low for word in words_low) or verb_behind):
            reading = phonetics.resolve(result.text, known_commands, known_names)
            if reading.text and reading.text != result.text:
                result.text = reading.text
                result.changes.extend(reading.changes)
                result.supplied_verb = result.supplied_verb or reading.supplied_verb
                for heard, options in reading.uncertain:
                    if not any(heard == item for item, _ in result.uncertain):
                        result.uncertain.append((heard, options))
    except Exception:
        pass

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

    # The model, and only for what the rules could not settle: a word that could
    # be two known things, or a command whose target the app does not know at
    # all - the case a Hindi or heavily mangled name lands in. It is never asked
    # to write the command, only to choose one of the words the app already has,
    # and an answer outside that list is thrown away.
    if use_model and not result.uncertain:
        target = unknown_target(result.text, known_names, known_commands)
        if target:
            chosen = ask_the_model(result.text, list(known_names), config)
            if chosen:
                result.text = _replace_target(result.text, target, chosen)
                result.changes.append((target, chosen))
    if use_model and result.uncertain:
        heard, options = result.uncertain[0]
        chosen = ask_the_model(result.text, options, config)
        if chosen:
            result.text = _replace_word(result.text, heard, chosen)
            result.changes.append((heard, chosen))
            result.uncertain = [item for item in result.uncertain if item[0] != heard]
    result.clean = not result.changes and not result.uncertain
    result.notice = take_problem()
    return result


#: Words that mean "open this thing". Only these phrases are offered to the
#: model as a name question, so an ordinary sentence is never sent anywhere.
TARGETING = ("open", "launch", "start", "run", "khol", "kholo", "kholo.", "chalu")


def unknown_target(text: str, names: Sequence[str],
                   commands: Sequence[str]) -> str:
    """The words after "open" when the app knows no program by that name.

    That is the shape of the complaint he reported: the command is heard, the
    program's name is not, and the app has nothing to open. Returns "" when the
    phrase is not that shape, so a sentence is never sent to a model.
    """
    words_in = text.split()
    if not 2 <= len(words_in) <= 5:
        return ""
    first = words_in[0].strip(vocabulary.PUNCTUATION).lower()
    if first not in TARGETING:
        return ""
    rest = " ".join(words_in[1:])
    bare = [word.strip(vocabulary.PUNCTUATION).lower() for word in words_in[1:]]
    for name in names:
        words_of_name = name.lower().split()
        for index in range(0, max(1, len(bare) - len(words_of_name) + 1)):
            if bare[index:index + len(words_of_name)] == words_of_name:
                return ""
    if not rest or rest.lower() in {name.lower() for name in names}:
        return ""
    # "open the door", "open my notes": a sentence with a thing in it, not a
    # program name heard wrong. Nothing is sent anywhere for those.
    if bare[0] in ("the", "a", "an", "my", "your", "his", "her", "this", "that",
                   "it", "them", "me", "us", "and", "or"):
        return ""
    if all(word in {word_.lower() for word_ in commands} for word in bare):
        return ""
    return rest


def _replace_target(text: str, target: str, chosen: str) -> str:
    """The unknown words swapped for the name they were taken to be."""
    head = text.split()[0]
    return head + " " + chosen


def _replace_word(text: str, heard: str, chosen: str) -> str:
    """One word swapped for the one it was taken to be, and nothing else moved."""
    out: List[str] = []
    for word in text.split():
        if word.strip(vocabulary.PUNCTUATION).lower() == heard.lower():
            tail = word[len(word.rstrip(vocabulary.PUNCTUATION)):]
            out.append(chosen + tail)
        else:
            out.append(word)
    return " ".join(out)
