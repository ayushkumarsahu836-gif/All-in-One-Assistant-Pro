"""Listening mode: spoken commands, with the microphone only open when asked.

The recognition itself is Windows' own System.Speech, driven through PowerShell,
so nothing has to be installed. On any other system, or when the recogniser is
missing, `listen` says so plainly and the person keeps typing - it never pretends
to hear something.

Two rules this module keeps:

* nothing listens unless the person types `listen`;
* stopping is immediate: Control C, or saying "stop listening", closes the
  microphone and says so before anything else happens.

Every step is said out loud and printed: the microphone is open, this is what
was heard, this is what is being done, this is the answer.
"""
from __future__ import annotations

import shutil
from typing import Callable, Optional

from . import winutil

#: How many empty answers in a row close the microphone. A recogniser that is
#: not really there never answers, and a loop that never ends is worse than
#: saying so and handing the keyboard back.
MAX_EMPTY = 60

#: What to say when listening cannot work here, and what to do instead.
NO_RECOGNITION = (
    "Listening needs Windows speech recognition, which comes with Windows. "
    "It is not available here, so nothing is listening. Type your commands as usual."
)

#: The PowerShell that listens once and prints what it heard, or nothing.
LISTEN_SCRIPT = r"""
Add-Type -AssemblyName System.Speech
$recognizer = New-Object System.Speech.Recognition.SpeechRecognitionEngine
$recognizer.LoadGrammar((New-Object System.Speech.Recognition.DictationGrammar))
$recognizer.SetInputToDefaultAudioDevice()
try {
  $result = $recognizer.Recognize([TimeSpan]::FromSeconds(TIMEOUT_SECONDS))
  if ($result) { [Console]::Out.Write($result.Text) }
} finally {
  $recognizer.Dispose()
}
"""


def available() -> bool:
    """Whether speech recognition can be driven on this machine."""
    if not winutil.is_windows():
        return False
    return bool(shutil.which("powershell") or shutil.which("pwsh"))


def heard_from_powershell(timeout: float = 8.0) -> str:
    """One recognition attempt through PowerShell. Empty when nothing was heard."""
    script = LISTEN_SCRIPT.replace("TIMEOUT_SECONDS", str(max(1, int(timeout))))
    code, out, _err = winutil.run_powershell(script, timeout=timeout + 15)
    if code != 0:
        return ""
    return " ".join((out or "").split()).strip()


def listen_once(recognizer: Optional[Callable[[float], str]] = None,
                timeout: float = 8.0) -> str:
    """One phrase, from whichever recogniser is available."""
    reader = recognizer or heard_from_powershell
    try:
        return (reader(timeout) or "").strip()
    except Exception:
        return ""


#: What counts as a yes when a doubtful phrase is read back. Only an answer
#: that plainly means yes runs the command.
YES_WORDS = {"yes", "yeah", "y", "yes please", "run it", "do it", "that is right",
             "correct", "right"}


def is_yes(text: str) -> bool:
    """Whether an answer to the read-back question means yes."""
    said = " ".join((text or "").lower().split()).strip(" .!?,")
    return said in YES_WORDS


#: The words that stop it, in the language he actually speaks in. "ruko" is the
#: one he reaches for when he wants it to stop at once, and "bas" is what a Hindi
#: speaker says when it has gone far enough.
STOP_WORDS = frozenset({
    "stop", "stop listening", "stop listening now", "quiet", "be quiet",
    "that is enough", "enough", "quit listening", "close the microphone",
    "ruko", "ruk jao", "bas", "bas karo", "chup", "band karo",
})

#: The Hindi roots that mean "stop it". They are matched on the transliterated
#: sentence, so रुको and ruko are the same word and बंद करो is "band karo".
STOP_ROOTS = ("ruk", "bas", "band", "chup", "khatam", "enough")


def is_stop(text: str) -> bool:
    """Whether a phrase means stop, including the Hindi words for it."""
    from . import hinglish

    said = " ".join((text or "").lower().split())
    if not said:
        return False
    if said in STOP_WORDS:
        return True
    # The same word said twice is one stop: "ruko ruko", "stop stop".
    words = said.split()
    if words and len(set(words)) == 1 and words[0] in STOP_WORDS:
        return True
    if hinglish.has_devanagari(said):
        latin = " ".join(hinglish.to_latin(said).lower().split())
        if latin in STOP_WORDS:
            return True
        for word in latin.split():
            if any(word.startswith(root) for root in STOP_ROOTS):
                return True
    return False


#: The phrases that put it away. "Sleep" on its own is left out on purpose:
#: that is the command that sends the computer to sleep, and the assistant must
#: not steal a word that already means something here.
SLEEP_WORDS = frozenset({
    "go to sleep", "go too sleep", "go to sleep now", "standby", "stand by",
    "sleep mode", "go to standby", "put yourself to sleep", "go into standby",
    "so jao", "so jaao", "so jao ab", "so jao abhi", "band ho jao",
})

#: The Hindi ways of saying it, matched on the transliterated sentence.
SLEEP_ROOTS = ("so jao", "so jaao", "band ho jao", "so jaa")


def is_sleep(text: str) -> bool:
    """Whether a phrase tells the assistant to go to sleep, in either language.

    It is checked before anything else, because it is the one phrase that has to
    happen at once: the interface goes away first and the words come after.
    """
    from . import hinglish

    said = " ".join((text or "").lower().split()).strip(" .,!?")
    if not said:
        return False
    if said in SLEEP_WORDS:
        return True
    if hinglish.has_devanagari(said):
        latin = " ".join(hinglish.to_latin(said).lower().split()).strip(" .,!?")
        if latin in SLEEP_WORDS:
            return True
        return any(root in latin for root in SLEEP_ROOTS)
    return any(root in said for root in SLEEP_ROOTS)


def describe_step(step: str, detail: str = "") -> str:
    """The words for one step of listening, said and printed."""
    line = {
        "open": "The microphone is open. Say a command, or say stop listening.",
        "heard": "I heard: " + detail,
        "nothing": "I did not catch that.",
        "silent": ("The microphone has been silent for a long time, so it is closed and nothing "
                   "is listening. Type listen to start it again whenever you want."),
        "doing": "Doing: " + detail,
        "done": "Done.",
        "closed": "The microphone is closed. Nothing is listening.",
        "unavailable": NO_RECOGNITION,
    }.get(step, step)
    return line
