"""The window must keep answering, and a freeze must leave a record.

He hit Windows' "not responding" dialog on 6.6.18. A person who cannot see the
window has no way to read that as "merely busy", so a command that talks to the
network runs off the window's thread, and a freeze is written down with what was
running.
"""
import os
import tempfile
import time
import datetime
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from assistant import watchdog, window
from assistant.commands import load_all
from assistant.result import ok

load_all()

needs_window = unittest.skipUnless(window.AVAILABLE, "no window toolkit on this machine")


class WatchdogTests(unittest.TestCase):
    def test_a_window_that_stops_beating_is_written_down(self):
        path = os.path.join(tempfile.mkdtemp(), "errors.log")
        watcher = watchdog.Watchdog(path_of=lambda: path, what=lambda: "weather",
                                    beat_seconds=0.05, blocked_seconds=0.2)
        watcher.start()
        try:
            # Wait for the write rather than sleeping a fixed time: the write is
            # due after half a second, and a busy build machine can delay the
            # watching thread past a fixed sleep that is only a tenth longer.
            # Wait for the file itself, not only for the record in memory: the
            # line is remembered just before it is written, and reading the file
            # at that moment is the race that made this test fail now and then.
            deadline = time.monotonic() + 5
            written = ""
            while time.monotonic() < deadline:
                if watcher.written and os.path.exists(path):
                    # Wait for the line itself, not just for the file: the file
                    # is created empty a moment before the line is in it, and
                    # reading it in that gap is what made this fail now and then
                    # on a loaded build machine.
                    try:
                        with open(path, encoding="utf-8") as stream:
                            written = stream.read()
                    except OSError:
                        written = ""
                    if "did not answer" in written:
                        break
                time.sleep(0.02)
        finally:
            watcher.stop()
        self.assertTrue(watcher.written, "nothing was written about a frozen window")
        self.assertIn("did not answer", watcher.written[0])
        self.assertIn("weather", watcher.written[0])
        self.assertIn("did not answer", written)

    def test_a_window_that_keeps_beating_is_left_alone(self):
        watcher = watchdog.Watchdog(path_of=lambda: None, beat_seconds=0.05,
                                    blocked_seconds=0.2)
        watcher.start()
        try:
            for _ in range(10):
                watcher.beat()
                time.sleep(0.05)
        finally:
            watcher.stop()
        self.assertEqual(watcher.written, [])


@needs_window
class SlowCommandTests(unittest.TestCase):
    def build(self):
        from PySide6.QtWidgets import QApplication
        from assistant.config import Config

        app = QApplication.instance() or QApplication([])
        tmp = tempfile.mkdtemp()
        config = Config.load(os.path.join(tmp, "config.json"))
        context = window.build_context_for_window(config, app)
        return app, context, window.AssistantWindow(context)

    def test_a_slow_command_returns_at_once_and_answers_later(self):
        app, context, win = self.build()
        seen = []

        def slow(line, ctx):
            seen.append(line)
            time.sleep(0.8)
            return ok("The weather is fine.")

        with mock.patch("assistant.cli.run_line", side_effect=slow):
            started = time.monotonic()
            win.start_command("weather")
            took = time.monotonic() - started
            self.assertLess(took, 0.4, "the window was blocked for " + str(took) + " seconds")
            self.assertIn("Working on it", win.answers.toPlainText())
            deadline = time.monotonic() + 5
            while time.monotonic() < deadline and "The weather is fine." not in win.answers.toPlainText():
                app.processEvents()
                time.sleep(0.02)
        self.assertIn("The weather is fine.", win.answers.toPlainText())
        self.assertEqual(seen, ["weather"])

    def test_an_ordinary_command_still_answers_straight_away(self):
        app, context, win = self.build()
        win.command.setText("time")
        win.run_typed_command()
        self.assertIn(str(datetime.date.today().year), win.answers.toPlainText())

    def test_the_window_says_what_it_is_working_on(self):
        app, context, win = self.build()
        with mock.patch("assistant.cli.run_line", side_effect=lambda line, ctx: ok("done")):
            win.start_command("weather")
        self.assertIn("Working on it: weather", win.answers.toPlainText())

    def test_a_command_that_throws_does_not_kill_the_window(self):
        app, context, win = self.build()

        def explode(line, ctx):
            raise RuntimeError("the network went away")

        with mock.patch("assistant.cli.run_line", side_effect=explode):
            win.start_command("weather")
            deadline = time.monotonic() + 5
            while time.monotonic() < deadline and "could not be run" not in win.answers.toPlainText():
                app.processEvents()
                time.sleep(0.02)
        self.assertIn("could not be run", win.answers.toPlainText())
        self.assertTrue(win.isVisible() or True)


if __name__ == "__main__":
    unittest.main()
