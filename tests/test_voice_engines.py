"""The voice engines that come from programs already on the machine.

These tests put small fake programs on the path, so the real code path is run:
what it looks for, what it hands over, and what it does when a program is
missing or fails. No sound is played and no voice engine is installed here.
"""
from __future__ import annotations

import contextlib
import os
import tempfile
import unittest
from pathlib import Path
from typing import Dict, Iterator

from assistant import speech
from tests.helpers import needs_posix


@contextlib.contextmanager
def fake_programs(scripts: Dict[str, str]) -> Iterator[Path]:
    """Put these small programs on the path, and nothing else."""
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        for name, body in scripts.items():
            path = root / name
            path.write_text(body, encoding="utf-8")
            path.chmod(0o755)
        old_path = os.environ.get("PATH", "")
        old_out = os.environ.get("FAKE_OUT")
        os.environ["PATH"] = str(root)
        os.environ["FAKE_OUT"] = str(root / "out.txt")
        try:
            yield root
        finally:
            os.environ["PATH"] = old_path
            if old_out is None:
                os.environ.pop("FAKE_OUT", None)
            else:
                os.environ["FAKE_OUT"] = old_out


STDIN_READER = '#!/bin/sh\n/bin/cat > "$FAKE_OUT"\n'
ARG_WRITER = '#!/bin/sh\nprintf "%s\\n" "$@" > "$FAKE_OUT"\n'
FAILING = '#!/bin/sh\necho "the voice broke" >&2\nexit 3\n'
SLOW = '#!/bin/sh\nwhile :; do :; done\n'


def written() -> str:
    path = Path(os.environ["FAKE_OUT"])
    return path.read_text(encoding="utf-8") if path.exists() else ""


class EngineDiscoveryTests(unittest.TestCase):
    def test_every_engine_is_listed_once(self):
        names = speech.BACKENDS
        self.assertEqual(len(names), len(set(names)))
        for expected in ("windows-sapi", "windows-powershell", "pyttsx3", "kokoro",
                         "piper", "espeak-ng", "espeak", "spd-say", "say"):
            self.assertIn(expected, names)

    @needs_posix
    def test_the_engines_from_other_programs_are_named(self):
        with fake_programs({"espeak-ng": STDIN_READER, "spd-say": ARG_WRITER,
                            "say": ARG_WRITER}):
            rows = dict((name, (ready, reason))
                        for name, ready, reason in speech.describe_backends())
        self.assertTrue(rows["espeak-ng"][0])
        self.assertTrue(rows["spd-say"][0])
        self.assertTrue(rows["say"][0])

    @needs_posix
    def test_a_missing_program_says_so_and_is_not_available(self):
        with fake_programs({}):
            backend = speech.CommandBackend("espeak-ng", "espeak-ng", [])
        self.assertFalse(backend.available)
        self.assertIn("espeak-ng", backend.problem)
        with self.assertRaises(RuntimeError):
            backend.speak("hello")

    @needs_posix
    def test_the_choice_of_engine_is_respected(self):
        with fake_programs({"espeak-ng": STDIN_READER, "say": ARG_WRITER}):
            chosen = speech.detect_backend(preferred="say")
            automatic = speech.detect_backend()
        self.assertEqual(chosen.name, "say")
        self.assertEqual(automatic.name, "espeak-ng")

    @needs_posix
    def test_an_unknown_preference_falls_back_instead_of_failing(self):
        with fake_programs({"spd-say": ARG_WRITER}):
            backend = speech.detect_backend(preferred="not-a-real-engine")
        self.assertEqual(backend.name, "spd-say")

    @needs_posix
    def test_nothing_on_the_machine_means_no_voice_at_all(self):
        with fake_programs({}):
            backend = speech.detect_backend()
        self.assertEqual(backend.name, "none")
        self.assertFalse(backend.available)


class EspeakTests(unittest.TestCase):
    @needs_posix
    def test_the_sentence_goes_in_on_standard_input(self):
        with fake_programs({"espeak-ng": STDIN_READER}):
            backend = speech.detect_backend(preferred="espeak-ng")
            backend.speak("Good morning. There are three reminders.")
            got = written()
        self.assertEqual(got, "Good morning. There are three reminders.")

    @needs_posix
    def test_speed_and_volume_are_passed_as_settings(self):
        with fake_programs({"espeak-ng": STDIN_READER}):
            backend = speech.espeak_backend("espeak-ng", "espeak-ng", 4, 50, "")
        self.assertIn("-s", backend.args)
        self.assertEqual(backend.args[backend.args.index("-s") + 1], str(175 + 4 * 15))
        self.assertEqual(backend.args[backend.args.index("-a") + 1], "100")

    @needs_posix
    def test_a_chosen_voice_is_passed(self):
        with fake_programs({"espeak-ng": STDIN_READER}):
            backend = speech.espeak_backend("espeak-ng", "espeak-ng", 0, 100, "en-gb")
        self.assertEqual(backend.args[backend.args.index("-v") + 1], "en-gb")

    @needs_posix
    def test_shell_characters_in_a_sentence_are_only_words(self):
        hostile = 'Say this; rm -rf /tmp/nothing $(touch /tmp/nothing) `id` && echo no'
        with fake_programs({"espeak-ng": STDIN_READER}):
            backend = speech.detect_backend(preferred="espeak-ng")
            backend.speak(hostile)
            got = written()
        self.assertEqual(got, hostile)

    @needs_posix
    def test_a_failing_program_is_reported_with_its_reason(self):
        with fake_programs({"espeak-ng": FAILING}):
            backend = speech.detect_backend(preferred="espeak-ng")
            with self.assertRaises(RuntimeError) as caught:
                backend.speak("hello")
        self.assertIn("3", str(caught.exception))
        self.assertIn("the voice broke", str(caught.exception))

    @needs_posix
    def test_a_program_that_never_finishes_gives_up(self):
        with fake_programs({"espeak-ng": SLOW}):
            backend = speech.CommandBackend("espeak-ng", "espeak-ng", ["--stdin"],
                                            use_stdin=True, timeout=0.4)
            with self.assertRaises(RuntimeError) as caught:
                backend.speak("hello")
        self.assertIn("did not finish", str(caught.exception))


class SpdSayTests(unittest.TestCase):
    @needs_posix
    def test_the_sentence_is_one_argument(self):
        with fake_programs({"spd-say": ARG_WRITER}):
            backend = speech.detect_backend(preferred="spd-say")
            backend.speak("Two words, one argument.")
            lines = written().splitlines()
            self.assertEqual(lines[-1], "Two words, one argument.")

    @needs_posix
    def test_speed_and_volume_are_scaled_to_its_range(self):
        with fake_programs({"spd-say": ARG_WRITER}):
            backend = speech.detect_backend(preferred="spd-say", rate=-3, volume=40)
        self.assertEqual(backend.args[backend.args.index("-r") + 1], "-30")
        self.assertEqual(backend.args[backend.args.index("-i") + 1], "-60")


class SayTests(unittest.TestCase):
    @needs_posix
    def test_the_mac_voice_takes_the_sentence_and_a_voice_name(self):
        with fake_programs({"say": ARG_WRITER}):
            backend = speech.detect_backend(preferred="say", rate=2, voice="Samantha")
            backend.speak("Read this out.")
            lines = written().splitlines()
            self.assertEqual(lines[-1], "Read this out.")
            self.assertIn("Samantha", lines)
            self.assertEqual(backend.args[backend.args.index("-r") + 1], str(175 + 2 * 15))


PIPER = '''#!/bin/sh
out=""
while [ "$#" -gt 0 ]; do
  if [ "$1" = "--output_file" ]; then out="$2"; shift 2; continue; fi
  shift
done
/bin/cat > "$FAKE_OUT"
printf 'RIFF....WAVE' > "$out"
'''

PLAYER = '#!/bin/sh\nprintf "%s\\n" "$@" >> "$FAKE_OUT.play"\n'


class PiperTests(unittest.TestCase):
    @needs_posix
    def test_a_voice_file_and_program_make_it_ready(self):
        with fake_programs({"piper": PIPER}) as root:
            model = root / "voice.onnx"
            model.write_bytes(b"not a real model")
            backend = speech.piper_backend("piper", str(model), 0, 100)
        self.assertTrue(backend.available)

    @needs_posix
    def test_it_says_why_it_cannot_start(self):
        with fake_programs({}):
            missing_both = speech.piper_backend("", "", 0, 100)
            missing_program = speech.piper_backend("piper", "/tmp/does-not-exist.onnx", 0, 100)
        self.assertFalse(missing_both.available)
        self.assertIn("piper_binary", missing_both.problem)
        self.assertFalse(missing_program.available)
        self.assertIn("Piper", missing_program.problem)

    @needs_posix
    def test_the_sentence_is_written_by_piper_and_then_played(self):
        with fake_programs({"piper": PIPER, "aplay": PLAYER}) as root:
            model = root / "voice.onnx"
            model.write_bytes(b"not a real model")
            backend = speech.piper_backend("piper", str(model), 0, 100)
            backend.speak("Piper is speaking.")
            spoke = written()
            played = (root / "out.txt.play").read_text(encoding="utf-8")
            self.assertEqual(spoke, "Piper is speaking.")
            self.assertTrue(played.strip().endswith(".wav"))


class SpeakerFallbackTests(unittest.TestCase):
    @needs_posix
    def test_a_missing_preferred_engine_does_not_silence_the_assistant(self):
        with fake_programs({"espeak-ng": STDIN_READER}):
            speaker = speech.Speaker(enabled=True, preferred="kokoro")
            name = speaker.voice_name
            speaker.say("Still here.")
            speaker.wait(10)
            spoke = written()
            speaker.close()
            self.assertEqual(name, "espeak-ng")
            self.assertEqual(spoke, "Still here.")

    @needs_posix
    def test_switching_speed_while_running_is_allowed_or_says_no(self):
        with fake_programs({"espeak-ng": STDIN_READER}):
            backend = speech.detect_backend(preferred="espeak-ng")
            backend.apply(rate=3)
        self.assertEqual(backend.rate, 3)


if __name__ == "__main__":
    unittest.main()
