"""Escape twice stops, real input pauses, and only one assistant acts at a time."""
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path

from assistant import interrupt


class KillSwitchTests(unittest.TestCase):
    def test_one_escape_does_nothing(self):
        switch = interrupt.KillSwitch()
        self.assertFalse(switch.on_escape(10.0))
        self.assertFalse(switch.stopped)

    def test_two_escapes_within_a_second_stop_everything(self):
        switch = interrupt.KillSwitch()
        switch.on_escape(10.0)
        self.assertTrue(switch.on_escape(10.6))
        self.assertTrue(switch.stopped)
        self.assertIn("twice", switch.reason)

    def test_two_escapes_apart_are_two_separate_presses(self):
        switch = interrupt.KillSwitch()
        switch.on_escape(10.0)
        self.assertFalse(switch.on_escape(12.0))
        self.assertFalse(switch.stopped)

    def test_reset_makes_it_usable_again(self):
        switch = interrupt.KillSwitch()
        switch.trigger("something")
        self.assertTrue(switch.stopped)
        switch.reset()
        self.assertFalse(switch.stopped)


class InputMonitorTests(unittest.TestCase):
    def test_watching_the_keys_says_so_where_it_cannot(self):
        monitor = interrupt.InputMonitor()
        started = monitor.start()
        if sys.platform.startswith("win"):
            self.assertTrue(started)
        else:
            self.assertFalse(started)
            self.assertFalse(monitor.should_stop())
            self.assertEqual(monitor.why(), "")
        monitor.stop()

    def test_a_stopped_switch_stops_the_plan_and_says_why(self):
        monitor = interrupt.InputMonitor()
        monitor.kill.trigger("Escape was pressed twice")
        self.assertTrue(monitor.should_stop())
        self.assertIn("Escape", monitor.why())

    def test_real_input_pauses_and_says_so(self):
        monitor = interrupt.InputMonitor()
        monitor.paused = True
        monitor.reason = "the keyboard was used"
        self.assertTrue(monitor.should_stop())
        self.assertIn("keyboard", monitor.why())

    def test_our_own_typing_is_marked(self):
        monitor = interrupt.InputMonitor()
        self.assertFalse(monitor._injecting)
        with monitor.injecting():
            self.assertTrue(monitor._injecting)
        self.assertFalse(monitor._injecting)


class ActorLockTests(unittest.TestCase):
    def test_only_one_assistant_may_act(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "acting.lock"
            first = interrupt.ActorLock(path)
            second = interrupt.ActorLock(path)
            self.assertTrue(first.acquire())
            self.assertFalse(second.acquire())
            first.release()
            self.assertTrue(second.acquire())
            second.release()

    def test_the_note_says_which_copy_is_acting_and_can_be_read_meanwhile(self):
        """The note lives in its own file, because the lock file cannot be read.

        Windows locks a byte range on the handle, and a file locked that way
        cannot be read through another handle until the lock goes. That is right
        for a lock and useless for a note, so the note is a separate file: this
        test reads it while the lock is held, which is what failed on Windows
        when both lived in one file.
        """
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "acting.lock"
            lock = interrupt.ActorLock(path)
            self.assertTrue(lock.acquire())
            self.assertEqual(lock.who(), str(os.getpid()))
            self.assertEqual(lock.note_path.read_text(encoding="utf-8").strip(), str(os.getpid()))
            lock.release()
            self.assertEqual(lock.who(), "")

    def test_the_lock_file_is_only_a_lock(self):
        """Nothing is ever read out of it, so it carries nothing."""
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "acting.lock"
            lock = interrupt.ActorLock(path)
            self.assertTrue(lock.acquire())
            self.assertEqual(path.stat().st_size, 0)
            lock.release()

    def test_a_crash_leaves_the_note_but_never_the_lock(self):
        """The note is a lead, the lock is the truth, and they say so."""
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "acting.lock"
            first = interrupt.ActorLock(path)
            self.assertTrue(first.acquire())
            # A copy that dies without releasing: the operating system lets go
            # of the lock, and only the note is left behind.
            first._handle.close()
            first._handle = None
            second = interrupt.ActorLock(path)
            self.assertTrue(second.acquire())
            self.assertEqual(second.who(), str(os.getpid()))
            second.release()

    def test_a_lock_that_cannot_be_made_does_not_stop_the_assistant(self):
        lock = interrupt.ActorLock(Path("/proc/nowhere/acting.lock"))
        self.assertTrue(lock.acquire())
        lock.release()


class WatchTests(unittest.TestCase):
    def test_the_watch_says_how_to_stop_it(self):
        with tempfile.TemporaryDirectory() as tmp:
            with interrupt.Watch(Path(tmp) / "acting.lock") as watch:
                self.assertTrue(watch.ready)
                words = watch.describe_watching()
                self.assertIn("Escape", words)
                self.assertFalse(watch.should_stop())

    def test_a_second_watch_is_refused_while_the_first_holds_the_screen(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "acting.lock"
            with interrupt.Watch(path) as first:
                self.assertTrue(first.ready)
                with interrupt.Watch(path) as second:
                    self.assertFalse(second.ready)

    def test_the_watch_gives_the_lock_back(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "acting.lock"
            with interrupt.Watch(path):
                pass
            with interrupt.Watch(path) as again:
                self.assertTrue(again.ready)

    def test_a_stop_from_elsewhere_is_honoured(self):
        with tempfile.TemporaryDirectory() as tmp:
            stop = {"now": False}
            with interrupt.Watch(Path(tmp) / "acting.lock",
                                 extra_stop=lambda: stop["now"]) as watch:
                self.assertFalse(watch.should_stop())
                stop["now"] = True
                self.assertTrue(watch.should_stop())


if __name__ == "__main__":
    unittest.main()
