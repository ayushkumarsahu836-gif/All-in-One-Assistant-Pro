"""The two intermittent faults, exercised many times instead of once.

He reported both as intermittent: Word sometimes not found, and a phrase run
more than once ("Word, Word, Word"). One green run proves nothing about a fault
like that, so these tests run each path many times and count.
"""
import os
import tempfile
import threading
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from assistant import hearing, window
from assistant.commands import apps, load_all

load_all()

WORD = r"C:\Program Files\Microsoft Office\root\Office16\WINWORD.EXE"
ROUNDS = 200


def found_word(name):
    return WORD if ("winword" in name.lower() or name.lower() == "word") else ""


class OpeningWordManyTimesTests(unittest.TestCase):
    def test_two_hundred_attempts_all_open_it(self):
        opened, failed, why = 0, [], {}
        for _ in range(ROUNDS):
            with mock.patch("assistant.winutil.is_windows", return_value=True), \
                 mock.patch.object(apps.winutil, "find_program", side_effect=found_word), \
                 mock.patch.object(apps.winutil, "start_process", return_value=(True, "Started")):
                worked, said = apps.open_app("word")
            if worked:
                opened += 1
            else:
                failed.append(said)
                why[said] = why.get(said, 0) + 1
        self.assertEqual(failed, [], why)
        self.assertEqual(opened, ROUNDS)


@unittest.skipUnless(window.AVAILABLE, "no window toolkit on this machine")
class SayingNothingWhileListeningTests(unittest.TestCase):
    def build(self):
        from PySide6.QtWidgets import QApplication

        app = QApplication.instance() or QApplication([])
        tmp = tempfile.mkdtemp()
        from assistant.config import Config
        config = Config.load(os.path.join(tmp, "config.json"))
        context = window.build_context_for_window(config, app)
        return app, context, window.AssistantWindow(context)

    def test_two_hundred_phrases_and_nothing_is_spoken_while_the_microphone_is_open(self):
        app, context, win = self.build()
        spoken_while_open = []
        ran = []

        def say(words):
            if win._mic_open:
                spoken_while_open.append(words)

        win.say = say
        context.speaker.say = say
        win.run_command = lambda line: ran.append(line)
        win._listening = True
        win._stop_listening = threading.Event()
        win._answering = threading.Event()
        for round_number in range(ROUNDS):
            win._mic_open = True
            try:
                result = hearing.Hearing(text="tell the time " + str(round_number),
                                         engine=hearing.ENGINE_LOCAL,
                                         confidence=0.9, level=50)
            finally:
                win._mic_open = False
            win.audio.emit(result)
            app.processEvents()
        self.assertEqual(spoken_while_open, [])
        self.assertEqual(len(ran), ROUNDS)

    def test_the_same_phrase_arriving_again_is_run_once(self):
        app, context, win = self.build()
        ran = []
        win.run_command = lambda line: ran.append(line)
        win._listening = True
        win._stop_listening = threading.Event()
        win._answering = threading.Event()
        for _ in range(5):
            win.handle_audio(hearing.Hearing(text="open word", engine=hearing.ENGINE_LOCAL,
                                            confidence=0.9, level=50))
        self.assertEqual(ran, ["open word"])
        self.assertIn("nothing was run twice", win.answers.toPlainText())

    def test_a_different_phrase_seconds_later_still_runs(self):
        app, context, win = self.build()
        ran = []
        win.run_command = lambda line: ran.append(line)
        win._listening = True
        win._stop_listening = threading.Event()
        win._answering = threading.Event()
        for words in ("open word", "tell the time", "open word"):
            win._last_phrase = ("", 0.0)
            win.handle_audio(hearing.Hearing(text=words, engine=hearing.ENGINE_LOCAL,
                                            confidence=0.9, level=50))
        self.assertEqual(ran, ["open word", "tell the time", "open word"])


if __name__ == "__main__":
    unittest.main()
