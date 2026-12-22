# The Android app

All-in-One Assistant Pro runs on an Android phone as a real app, not a web page
in a frame. The app is written in Kotlin with Jetpack Compose, and it carries
the same `assistant` package the Windows and Linux builds carry: the phone does
not have its own copy of the rules, it has the same code. A fix made for the
desktop is a fix on the phone the moment the APK is built, and the build copies
that package in rather than keeping a second one that could drift.

## Installing it

1. Open the release page and download the file ending in `-android.apk`.
2. Android will say it cannot install apps from this source. That is normal for
   any app that did not come from the Play Store. Press **Settings** on that
   message, turn on **Allow from this source** for the app you are using to open
   the file (Chrome, or Files), and come back.
3. Google Play Protect will then say it does not recognise the app and offer
   **Install anyway**. Press it. Play Protect scans apps it has seen before; a
   new app that few people have installed yet has no reputation, and that is the
   whole reason for the warning.
4. Open the app. The first start takes a few seconds while the brain inside it
   unpacks.

Nothing is hidden about that warning: an APK that is not in the Play Store will
always get it, and there is no honest way to make it go away except publishing
in the Play Store.

## What it can do

Everything the desktop app can do, from the same commands: the notes, the to-do
list, the timers, the model catalogue with both routes for every model, `use`,
`use download`, `use api`, the local-fails-then-switch-to-the-API fallback, the
honest failure messages, and the eight safe commands that a model reached over a
link is offered.

The app has five screens, each a plain list of words:

* **Chat**: type a command, press Run, and the answer appears and is announced.
  Dictate puts your voice into the command field using the phone's own speech
  recogniser. Speak answer reads the answer with the phone's own voice.
* **Settings**: where the model runs, the model name, an address for a gateway
  of your own, and the API key. The key is stored in the app's own storage and is
  never shown again after it is saved.
* **Models**: every model in the catalogue, with what it needs, whether it runs
  here or at a provider, and a button for each route it has: **Use the
  download** or **Use the API**.
* **Help**: the full command list, read from the app itself.
* **What the phone cannot do**: the honest list, in the app, in the same words
  the desktop uses.

## What the phone cannot do, and why

* **Driving other apps** (click, type, and the screen-reader helpers). Windows
  lets one program read and press another program's buttons; Android does not,
  on purpose, for any app. These commands say so instead of doing nothing.
* **The local speech engines** (Piper, Kokoro, Coqui, MeloTTS, StyleTTS2,
  Parler, Bark). They are Windows programs. The phone reads answers with
  Android's own voice, and every one of those engines still appears in the voice
  list marked as not available here.
* **Downloading a model to run on the phone.** That needs Ollama, which does not
  run on Android. A model that can only be downloaded says so, and its API route
  is offered in its place.
* **Opening Windows programs** (Notepad, Excel, Calculator) and **power
  actions** (shut down, restart, sleep). Android has no equivalent, so the app
  says that rather than pretending.

## Screen readers

The app is built for TalkBack and Jieshuo:

* every control is a real button or a real field with words on it, and there is
  no icon without a label anywhere in the app;
* the reading order is the order the screen is written in, top to bottom;
* the answer is a live region, so a new answer is read without moving focus;
* headings are marked as headings, so both readers can jump between them;
* every control is at least 48dp tall, and all text is in `sp`, so the phone's
  own font size setting still wins;
* nothing depends on seeing the screen: no colour carries meaning, no control is
  reachable only by a gesture, and the transcript is text, not a picture.

## Building it

The GitHub Actions workflow `build-android.yml` builds it on the same runner the
desktop line uses:

```
gradle -p android assembleDebug
```

The APK lands in `android/app/build/outputs/apk/debug/app-debug.apk`. Pushing a
tag such as `v6.6.0` attaches the APK to that release beside the Windows setups.

The build copies `assistant/` into `android/app/src/main/python/assistant/`
first, so the app is always built from the code in this repository. Gradle does
that itself; `android/prepare.sh` does the same thing when building by hand.

## What has been proven, and what has not

Proven, on the build machine:

* the Python the app carries answers the real commands, and `tests/test_android.py`
  runs them;
* the model picker is generated from `assistant/catalog.py`, so it cannot list a
  model the desktop does not know or a route the desktop does not offer;
* the screens contain no unlabelled control, and the manifest asks for the
  network and nothing else;
* the app compiles and lint passes, and the APK is produced by the workflow.

Not proven yet: that the app opens and behaves on a real phone. No emulator runs
in this build and no phone was used. The first person to install it is the first
test of that, and any screen that misbehaves should be reported with what the
screen reader said.
