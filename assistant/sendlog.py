"""Hand the log over without needing anyone to find a folder for him.

A blind person on Windows may have no mail program configured at all, so a button
that only opens one can do nothing and look broken. What happens instead:

1. every log file is put into one zip, in a folder a person would look in - the
   Desktop when there is one, otherwise the folder the settings live in;
2. the full path is said out loud and shown on screen;
3. the folder is opened with that zip already selected, so it is a matter of
   pressing Send in whatever he uses;
4. nothing is offered to send it: the file is his to attach to a message to
   whoever is helping him, and the program never sends or uploads it itself.

Nothing is ever uploaded. The file leaves the machine only when he sends it.
"""
from __future__ import annotations

import os
import zipfile
from pathlib import Path
from typing import List, Optional, Tuple

from . import applog


def log_files(folder) -> List[Path]:
    """Every log file that exists, newest first, including the rotated ones."""
    base = applog.log_path(folder)
    found = [base] if base.exists() else []
    for number in range(1, applog.BACKUPS + 1):
        older = Path(str(base) + "." + str(number))
        if older.exists():
            found.append(older)
    return found


def place_for_bundle(folder) -> Path:
    """Where to put the zip: in the log folder itself, which is a place he knows.

    The Desktop was the old answer and it is a bad one for a blind person: on a
    fresh machine it may not exist, and on a managed one it may be redirected.
    The log folder is made at first launch, is named plainly, and is the folder
    sendlog already tells him about.
    """
    return Path(str(folder))


def bundle(folder, when: str) -> Tuple[Optional[Path], str]:
    """Write one zip of the logs. Returns (path, what to say about it)."""
    files = log_files(folder)
    if not files:
        return None, ("There is no log yet: nothing has been recorded on this machine. "
                      "Run a command or two, then ask again.")
    target_folder = place_for_bundle(folder)
    try:
        target_folder.mkdir(parents=True, exist_ok=True)
    except OSError:
        target_folder = Path(str(folder))
    from . import __version__

    # The version and the date in the name, so two logs sent days apart can be
    # told apart without opening them.
    name = "all-in-one-assistant-log-" + str(__version__) + "-" + when + ".zip"
    target = target_folder / name
    try:
        with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
            for path in files:
                archive.write(str(path), arcname=path.name)
            archive.writestr("read-me.txt",
                             "The log of the All-in-One Assistant, from this machine only.\n"
                             "It holds what was said, what was understood, what ran, and any\n"
                             "error with its traceback. It was not sent anywhere.\n")
    except OSError as exc:
        return None, "The log could not be put in one file: " + str(exc)
    # It holds his own words, so only the person who made it may read it.
    try:
        os.chmod(target, 0o600)
    except OSError:
        pass
    return target, ("The log is in one file at " + str(target) + ". It is "
                    + str(target.stat().st_size) + " bytes, and it stays on this machine "
                    "unless you send it.")


def reveal(path) -> bool:
    """Open the folder with that file selected, on Windows."""
    target = Path(str(path))
    if not target.exists():
        return False
    if os.name != "nt":
        return False
    from . import proc

    try:
        # Started through the one place this program starts processes, so a
        # folder opening is as visible as anything else it runs.
        proc.popen(["explorer", "/select," + str(target)])
        return True
    except OSError:
        return False
