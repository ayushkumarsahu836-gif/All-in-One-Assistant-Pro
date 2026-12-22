"""Tests for timers and the words used to describe a duration."""
import tempfile
import time
import unittest

from assistant.cli import dispatch
from assistant.commands.timers_cmd import parse_duration, split_duration
from assistant.timers import TimerManager, describe
from tests.helpers import make_context


class ParseDurationTests(unittest.TestCase):
    def test_plain_number_means_minutes(self):
        self.assertEqual(parse_duration("10"), 600)

    def test_seconds_suffix(self):
        self.assertEqual(parse_duration("90s"), 90)

    def test_minutes_suffix(self):
        self.assertEqual(parse_duration("5m"), 300)

    def test_hours_and_minutes(self):
        self.assertEqual(parse_duration("1h30m"), 5400)

    def test_hours_only(self):
        self.assertEqual(parse_duration("2h"), 7200)

    def test_zero_is_refused(self):
        self.assertIsNone(parse_duration("0"))

    def test_rubbish_is_refused(self):
        for text in ("", "abc", "10x", "-5", "1.5h"):
            self.assertIsNone(parse_duration(text), text)


class UnitWordTests(unittest.TestCase):
    """A unit word after the number is the unit, not the start of the label."""

    def test_every_unit_word_belongs_to_the_length(self):
        units = {"minute": 60, "minutes": 60, "min": 60, "mins": 60,
                 "hour": 3600, "hours": 3600, "second": 1, "seconds": 1}
        for word, unit in units.items():
            seconds, label = split_duration(["2", word, "tea"])
            self.assertEqual(seconds, 2 * unit, word)
            self.assertEqual(label, "tea", word)

    def test_a_unit_word_with_no_label_leaves_the_label_empty(self):
        self.assertEqual(split_duration(["2", "minutes"]), (120, ""))

    def test_a_longer_label_after_the_unit_word_is_kept_whole(self):
        self.assertEqual(split_duration(["2", "minutes", "tea", "with", "milk"]),
                         (120, "tea with milk"))

    def test_the_forms_that_worked_before_still_work(self):
        self.assertEqual(split_duration(["10", "tea"]), (600, "tea"))
        self.assertEqual(split_duration(["90s", "tea"]), (90, "tea"))
        self.assertEqual(split_duration(["1h30m", "tea"]), (5400, "tea"))
        self.assertEqual(split_duration(["5m"]), (300, ""))
        self.assertEqual(split_duration([]), (None, ""))

    def test_a_word_that_is_not_a_unit_is_still_a_label(self):
        self.assertEqual(split_duration(["5", "minutesplease"]), (300, "minutesplease"))

    def test_the_command_saves_the_length_and_the_label(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            result = dispatch("timer", ["2", "minutes", "tea"], context)
            running = context.timers.active()
            context.timers.cancel_all()
        self.assertTrue(result.ok, result.text)
        self.assertEqual(len(running), 1)
        self.assertEqual(running[0].seconds, 120)
        self.assertEqual(running[0].label, "tea")
        self.assertIn("2 minutes", result.text)
        self.assertIn("tea", result.text)

    def test_the_command_with_a_unit_word_and_no_label(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            result = dispatch("timer", ["90", "seconds"], context)
            running = context.timers.active()
            context.timers.cancel_all()
        self.assertEqual(running[0].seconds, 90)
        self.assertEqual(running[0].label, "")
        self.assertIn("1 minute 30 seconds", result.text)


class DescribeTests(unittest.TestCase):
    def test_zero(self):
        self.assertEqual(describe(0), "0 seconds")

    def test_seconds(self):
        self.assertEqual(describe(1), "1 second")
        self.assertEqual(describe(45), "45 seconds")

    def test_minutes_and_seconds(self):
        self.assertEqual(describe(90), "1 minute 30 seconds")

    def test_hours(self):
        self.assertEqual(describe(3600), "1 hour")
        self.assertEqual(describe(7200), "2 hours")

    def test_hours_and_minutes(self):
        self.assertEqual(describe(3660), "1 hour 1 minute")


class TimerManagerTests(unittest.TestCase):
    def test_timer_fires_and_reports(self):
        messages = []
        manager = TimerManager(messages.append)
        manager.add(0.1, "tea")
        deadline = time.monotonic() + 5.0
        while not messages and time.monotonic() < deadline:
            time.sleep(0.02)
        self.assertEqual(len(messages), 1)
        self.assertIn("tea", messages[0])
        self.assertEqual(manager.active(), [])

    def test_numbers_go_up(self):
        manager = TimerManager(lambda message: None)
        first = manager.add(30)
        second = manager.add(60)
        self.assertEqual((first.number, second.number), (1, 2))
        manager.cancel_all()

    def test_cancel_stops_the_timer(self):
        messages = []
        manager = TimerManager(messages.append)
        timer = manager.add(0.2)
        self.assertTrue(manager.cancel(timer.number))
        time.sleep(0.4)
        self.assertEqual(messages, [])

    def test_cancel_unknown_number(self):
        manager = TimerManager(lambda message: None)
        self.assertIsNone(manager.cancel(7))

    def test_zero_length_timer_is_refused(self):
        manager = TimerManager(lambda message: None)
        with self.assertRaises(ValueError):
            manager.add(0)

    def test_remaining_counts_down(self):
        manager = TimerManager(lambda message: None)
        timer = manager.add(30)
        self.assertGreater(timer.remaining(), 25)
        manager.cancel_all()


if __name__ == "__main__":
    unittest.main()
