# The Windows installer

`installer/All-in-One-Assistant-Pro.iss` is an Inno Setup script. It takes the
exe that PyInstaller builds and turns it into a normal Windows installer:
a Start Menu entry, an optional desktop shortcut, the licence, the README, and
an uninstaller that appears in Apps and Features.

An installer can only be built on Windows, and this project is developed on
Linux, so the build runs on GitHub's Windows machines.

## How it is built

`.github/workflows/build-installer.yml` does all of it on a Windows runner:

1. runs the automated tests, so a broken build never becomes an installer
2. reads the version from `assistant/__init__.py`
3. builds `All-in-One-Assistant-Pro.exe` with PyInstaller
4. installs Inno Setup
5. compiles the installer with that version
6. keeps the installer with the run, and attaches it to the release when a tag
   was pushed

There are two ways to start it:

- **Push a tag.** `git tag v1.1.0` then `git push origin v1.1.0`. The workflow
  builds everything and attaches the installer to the release for that tag.
  The release is created if it does not exist yet, with notes from the commits.
- **Run it by hand.** Actions tab, "Build the Windows installer", Run workflow.
  Nothing is attached to a release; the installer is kept at the bottom of the
  run page under Artifacts, named
  `All-in-One-Assistant-Pro-<version>-setup`.

The PyInstaller command carries `--collect-submodules assistant`, and it has
to: the command modules are imported by name at run time, so a single-file
build made without it starts and then stops with `No module named
'assistant.commands.core'`. Every installer before 4.0.1 had that fault.

A run takes about five minutes, most of it PyInstaller and Inno Setup
installing.

## The one manual step

If the workflow cannot run at all (Actions turned off, or no permission to
attach files to a release), build it on any Windows machine:

1. Install Python 3.9 or newer from python.org.
2. Install Inno Setup 6 from jrsoftware.org.
3. In the project folder, run `build_exe.bat`. It leaves the exe in `dist\`.
4. Open a Command Prompt in the project folder and run:

       "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" installer\All-in-One-Assistant-Pro.iss

   The installer appears in `dist\installer\`, named
   `All-in-One-Assistant-Pro-1.1.0-setup.exe`.
5. Upload that file to the release by hand: on the release page, Edit, then
   drag the file into the box at the bottom, then Update release.

To build a different version number, pass it in:
`ISCC.exe /DMyAppVersion=1.2.0 installer\All-in-One-Assistant-Pro.iss`.

## Installing it, with no mouse

1. Download `All-in-One-Assistant-Pro-<version>-setup.exe` from the releases
   page.
2. Press the Windows key, type the first letters of the file name, press Enter.
   If Windows asks whether to allow the app to make changes, say yes.
3. The installer opens on the welcome page. Press Enter.
4. The licence page appears. Press Alt+A to accept, or Tab to the Next button
   and press Enter.
5. Choose the folder, or leave the one offered. Press Enter.
6. Choose whether you want a desktop shortcut. It is off by default; press
   Space on it if you want one.
7. Press Enter on Install. It takes a few seconds.
8. On the last page, "Start All-in-One Assistant Pro now" is already ticked.
   Press Enter to finish and start it.

It installs for the current user, so no administrator password is needed.

To remove it: Settings, Apps, Installed apps, All-in-One Assistant Pro,
Uninstall. Or Start Menu, All-in-One Assistant Pro, Uninstall.

## What is verified, and what is not

Verified on this project:

- the exe is built by PyInstaller with the same command the workflow uses
- the installer script is written for Inno Setup 6 and uses only standard
  entries
- the workflow runs the tests before building

Not verified here, because neither can run on this Linux machine:

- the exe starting on Windows
- the installer building, and the installed program starting

The first workflow run is the real test of both. If a step fails, the run page
shows which one and why.


## No console window

The 64-bit setup carries a windowed build: PyInstaller's `--windowed`, so the
executable's PE subsystem is 2 (Windows GUI) and no console window opens with
it. The build job reads that byte out of the file it just made and fails if it
is 3, so a console build cannot reach a release by accident.

From 7.1 this is history: Windows is 64-bit only, and the 32-bit job is gone
from the workflow. The assets from older versions stay where they are. The
32-bit build was a window too, and this is how it was done. PySide6 has no 32-bit
Windows package, but PySide2 (Qt5) 5.15.2.1 does, up to Python 3.10. The 32-bit
job therefore uses Python 3.10 x86 and installs PySide2, and the program imports
PySide6 first and falls back to PySide2, so the same code and the same settings
dialog run on both. A step before the build prints which Qt was found, and the
PE subsystem check then applies to the 32-bit exe as well, so neither build can
reach a release as a console program. The 32-bit setup file is not published yet;
only the single .exe.

The Start menu entry, the desktop shortcut, the Program Files folder and the
uninstall entry all read All-in-One Assistant Pro, with no version after it.
