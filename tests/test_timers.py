"""Tests for timers and the words used to describe a duration."""
import time
import unittest

from assistant.commands.timers_cmd import parse_duration
from assistant.timers import TimerManager, describe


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
