"""Timers that survive closing the window."""
import contextlib
import io
import json
import tempfile
import time
import unittest
from datetime import datetime, timedelta
from pathlib import Path

from assistant import cli
from assistant.timers import TimerManager


class PersistenceTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.path = Path(self._tmp.name) / "timers.json"

    def tearDown(self):
        self._tmp.cleanup()

    def test_a_running_timer_is_written_down(self):
        manager = TimerManager(lambda message: None, self.path)
        manager.add(300, "tea")
        saved = json.loads(self.path.read_text())
        self.assertEqual(len(saved), 1)
        self.assertEqual(saved[0]["label"], "tea")
        self.assertEqual(saved[0]["number"], 1)
        manager.cancel_all()

    def test_cancelling_removes_it_from_the_file(self):
        manager = TimerManager(lambda message: None, self.path)
        timer = manager.add(300, "tea")
        manager.cancel(timer.number)
        self.assertEqual(json.loads(self.path.read_text()), [])

    def test_a_timer_is_picked_up_again(self):
        manager = TimerManager(lambda message: None, self.path)
        manager.add(300, "tea")
        manager.cancel_all()

        # Put the timer back by hand, as if the window had been closed.
        end = datetime.now() + timedelta(seconds=120)
        self.path.write_text(json.dumps([{"number": 4, "ends_at": end.isoformat(timespec="seconds"), "label": "tea"}]))

        restored = TimerManager(lambda message: None, self.path)
        finished = restored.restore()
        self.assertEqual(finished, [])
        running = restored.active()
        self.assertEqual(len(running), 1)
        self.assertEqual(running[0].number, 4)
        self.assertEqual(running[0].label, "tea")
        self.assertGreater(running[0].remaining(), 100)
        restored.cancel_all()

    def test_a_timer_that_finished_while_away_is_reported(self):
        end = datetime.now() - timedelta(minutes=5)
        self.path.write_text(json.dumps([{"number": 2, "ends_at": end.isoformat(timespec="seconds"), "label": "exam"}]))
        manager = TimerManager(lambda message: None, self.path)
        finished = manager.restore()
        self.assertEqual(len(finished), 1)
        self.assertEqual(finished[0][0], 2)
        self.assertEqual(finished[0][1], "exam")
        self.assertEqual(manager.active(), [])

    def test_the_next_number_does_not_clash(self):
        end = datetime.now() + timedelta(seconds=300)
        self.path.write_text(json.dumps([{"number": 7, "ends_at": end.isoformat(timespec="seconds"), "label": ""}]))
        manager = TimerManager(lambda message: None, self.path)
        manager.restore()
        new_timer = manager.add(60)
        self.assertEqual(new_timer.number, 8)
        manager.cancel_all()

    def test_a_broken_file_is_ignored(self):
        self.path.write_text("{not json at all")
        manager = TimerManager(lambda message: None, self.path)
        self.assertEqual(manager.restore(), [])
        self.assertEqual(manager.active(), [])

    def test_entries_without_a_time_are_skipped(self):
        self.path.write_text(json.dumps([{"number": 1}, {"label": "no number"}, "nonsense"]))
        manager = TimerManager(lambda message: None, self.path)
        self.assertEqual(manager.restore(), [])

    def test_no_file_means_no_timers_and_no_error(self):
        manager = TimerManager(lambda message: None, self.path)
        self.assertEqual(manager.restore(), [])

    def test_a_timer_without_a_file_still_works(self):
        manager = TimerManager(lambda message: None)
        timer = manager.add(60)
        self.assertEqual(timer.remaining() > 0, True)
        manager.cancel_all()

    def test_a_restored_timer_actually_fires(self):
        end = datetime.now() + timedelta(seconds=2)
        self.path.write_text(json.dumps([{"number": 3, "ends_at": end.isoformat(), "label": "done"}]))
        messages = []
        manager = TimerManager(messages.append, self.path)
        manager.restore()
        deadline = time.monotonic() + 8.0
        while not messages and time.monotonic() < deadline:
            time.sleep(0.1)
        self.assertTrue(messages, "the restored timer never fired")
        self.assertIn("done", messages[0])


class OneShotTimerTests(unittest.TestCase):
    """`python3 main.py timers` must answer about the timers that are running."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.folder = Path(self._tmp.name)
        self.config_path = self.folder / "config.json"
        self.timers_path = self.folder / "timers.json"
        end = datetime.now() + timedelta(minutes=5)
        self.timers_path.write_text(json.dumps([
            {"number": 3, "ends_at": end.isoformat(timespec="seconds"), "label": "tea"},
        ]))

    def tearDown(self):
        self._tmp.cleanup()

    def run_one_shot(self, *words):
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = cli.main(["--config", str(self.config_path), "--no-speech"] + list(words))
        return code, buffer.getvalue()

    def test_the_one_shot_list_shows_the_saved_timer(self):
        code, printed = self.run_one_shot("timers")
        self.assertEqual(code, 0, printed)
        self.assertIn("3:", printed)
        self.assertIn("tea", printed)
        self.assertNotIn("No timers are running", printed)

    def test_the_one_shot_cancel_stops_a_saved_timer(self):
        code, printed = self.run_one_shot("canceltimer", "3")
        self.assertEqual(code, 0, printed)
        self.assertIn("Timer 3 cancelled", printed)
        self.assertEqual(json.loads(self.timers_path.read_text()), [])

    def test_the_one_shot_cancel_still_refuses_a_number_that_is_not_running(self):
        code, printed = self.run_one_shot("canceltimer", "9")
        self.assertEqual(code, 1, printed)
        self.assertIn("no running timer with that number", printed)

    def test_a_timer_that_finished_while_away_is_reported_in_one_shot_mode(self):
        gone = datetime.now() - timedelta(minutes=5)
        self.timers_path.write_text(json.dumps([
            {"number": 7, "ends_at": gone.isoformat(timespec="seconds"), "label": "exam"},
        ]))
        _code, printed = self.run_one_shot("timers")
        self.assertIn("Timer 7 finished while the assistant was closed: exam.", printed)


if __name__ == "__main__":
    unittest.main()
