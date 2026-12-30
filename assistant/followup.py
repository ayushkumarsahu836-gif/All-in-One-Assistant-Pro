"""What to ask once a program is open, in that program's own terms.

Opening a program is only half of what he asked for. "Open Excel" means he has
work in mind, and the question that helps is about that work - a sheet, a total,
a chart - not a general one about files and web addresses, which is the browser's
question and means nothing in a spreadsheet.

So each program it can open has its own follow-up here: one sentence naming the
program, then two or three things that are actually done in it. The browser gets
the browser's question, and only the browser gets it.

Nothing here opens anything or decides anything. It is one sentence, said after
a program has opened, and a program that is not in the table simply gets none -
better silence than a question about the wrong program.
"""
from __future__ import annotations

from typing import Dict, List, Optional, Tuple

#: program key -> (the question, what can be done in it)
#: The key is the name the app knows the program by, in commands.apps.KNOWN_APPS.
WORK: Dict[str, Tuple[str, List[str]]] = {
    "excel": ("What would you like to do in Excel?",
              ["put your marks in a sheet", "add up a column",
               "work out an average", "make a chart"]),
    "word": ("What would you like to do in Word?",
             ["write a new document", "open one you already have",
              "check the spelling", "make the text bigger"]),
    "powerpoint": ("What would you like to do in PowerPoint?",
                   ["start a new slide show", "open one you have",
                    "add a slide", "read the slide on screen"]),
    "notepad": ("What would you like to do in Notepad?",
                ["write a note", "open a text file", "read what is in one"]),
    "calculator": ("What would you like to work out?",
                   ["say the sum out loud instead - for example, what is 15 percent of 2400",
                    "or ask me to convert a measurement"]),
    "explorer": ("What would you like to do in File Explorer?",
                 ["open your Documents", "open your Downloads",
                  "find a file by name", "see how much space is left"]),
    "files": ("What would you like to do in File Explorer?",
              ["open your Documents", "open your Downloads", "find a file by name"]),
    "file explorer": ("What would you like to do in File Explorer?",
                      ["open your Documents", "open your Downloads",
                       "find a file by name"]),
    "taskmanager": ("Task Manager is open. Do you want me to tell you what is using the "
                    "computer instead? Say what is using my memory.",
                    []),
    "settings": ("Settings is open. What would you like to change?",
                 ["the microphone", "the voice", "the brightness", "the network"]),
    "paint": ("What would you like to do in Paint?",
              ["start a new picture", "open a picture you have"]),
    "cmd": ("Command Prompt is open. Do you want me to run something there instead?",
            []),
    "vs code": ("What would you like to do in Visual Studio Code?",
                ["open a folder", "open a file", "start a new file"]),
    "visual studio code": ("What would you like to do in Visual Studio Code?",
                           ["open a folder", "open a file", "start a new file"]),
}

#: The browser, in the browser's own terms: an address, a search, or a page he
#: already has. This question is deliberately not in the table above and is
#: reached only by the browser names below, so it can never be asked about a
#: spreadsheet.
BROWSER_NAMES = ("browser", "chrome", "google chrome", "edge", "firefox", "brave")

BROWSER = ("The browser is open. Do you want to open a web address, search for "
           "something, or open a page you saved?")

#: What is offered for the browser, said after the question.
BROWSER_OPTIONS = ["search the web for train times", "open youtube.com",
                   "open a page you saved"]


def question_for(name: str) -> str:
    """The question to ask after this program opens, or nothing.

    A name the table does not know gets no question: a made-up one would be
    worse than silence, and a blind person cannot glance at the screen to see
    that the app guessed wrong.
    """
    key = " ".join((name or "").lower().split())
    if not key:
        return ""
    if key in BROWSER_NAMES:
        return BROWSER
    found = WORK.get(key)
    if found is None:
        return ""
    question, options = found
    if not options:
        return question
    return question + " For example: " + "; ".join(options) + "."


def after_opening(name: str, message: str = "") -> str:
    """The message that opens a program, with the question for that program on it.

    The question is appended, never substituted: he still hears which program
    opened and how it was found, and then what can be done in it.
    """
    question = question_for(name)
    said = (message or "").strip()
    if not question:
        return said
    if not said:
        return question
    return said + " " + question


#: What to say when a program is closed, in the same terms as opening it.
#: A window title carries the program's name inside it - "Book1 - Excel" - so the
#: match is by the name appearing in the title, not by the title being the name.
CLOSING: Dict[str, str] = {
    "excel": "If Excel asks whether to save, say save or do not save.",
    "word": "If Word asks whether to save, say save or do not save.",
    "powerpoint": "If PowerPoint asks whether to save, say save or do not save.",
    "notepad": "If Notepad asks whether to save, say save or do not save.",
    "paint": "If Paint asks whether to save, say save or do not save.",
    "explorer": "Only the window closes; your files stay where they are.",
    "visual studio code": "If it asks whether to save, say save or do not save.",
    "cmd": "Anything running in it stops with it.",
}

#: The browser's own closing line, kept out of the table above so a browser
#: sentence can never be said about a spreadsheet.
BROWSER_CLOSING = "Its tabs close with it, and nothing is saved for next time."


def after_closing(title: str, message: str = "") -> str:
    """What to say once a window has been asked to close, in its own terms."""
    said = (message or "").strip()
    low = " ".join((title or "").lower().split())
    extra = ""
    if any(name in low for name in BROWSER_NAMES):
        extra = BROWSER_CLOSING
    else:
        for name in sorted(CLOSING, key=len, reverse=True):
            if name in low:
                extra = CLOSING[name]
                break
    if not extra:
        return said
    return (said + " " + extra).strip() if said else extra


def programs_with_a_question() -> List[str]:
    """Every program that gets a follow-up, for the tests and the report."""
    return sorted(set(list(WORK) + list(BROWSER_NAMES)))
