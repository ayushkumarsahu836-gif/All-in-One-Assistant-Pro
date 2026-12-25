"""Instant commands: the phrases that cost no model call and no key.

Freefall's instant-command idea, merged with the Windows Voice Access words this
assistant already understands: a phrase that matches becomes an ordinary command
line, and everything else goes to the model exactly as before.
"""
import unittest

from assistant import voiceaccess


class InstantKeyTests(unittest.TestCase):
    def setUp(self):
        voiceaccess.forget()

    def test_the_browsers_own_keys_work_without_a_model(self):
        cases = {
            "next tab": ("press", ["control", "tab"]),
            "previous tab": ("press", ["control", "shift", "tab"]),
            "zoom in": ("press", ["control", "="]),
            "zoom out": ("press", ["control", "-"]),
            "go back": ("press", ["alt", "left"]),
            "go forward": ("press", ["alt", "right"]),
            "new tab": ("press", ["control", "t"]),
            "reload the page": ("press", ["f5"]),
        }
        for phrase, (command, args) in cases.items():
            plan = voiceaccess.resolve(phrase)
            self.assertIsNotNone(plan, phrase)
            self.assertEqual(plan.command, command, phrase)
            self.assertEqual(list(plan.args), args, phrase)

    def test_his_own_words_work_beside_the_english_ones(self):
        self.assertEqual(voiceaccess.resolve("agla tab").args, ("control", "tab"))
        self.assertEqual(voiceaccess.resolve("bada karo").args, ("control", "="))
        self.assertEqual(voiceaccess.resolve("peeche jao").args, ("alt", "left"))


class PageScrollingTests(unittest.TestCase):
    def setUp(self):
        voiceaccess.forget()

    def test_a_page_is_a_page_and_not_one_notch(self):
        for phrase in ("page down", "scroll down a page"):
            plan = voiceaccess.resolve(phrase)
            self.assertEqual(plan.command, "scroll", phrase)
            self.assertEqual(plan.args, ("down", str(voiceaccess.PAGE_NOTCHES)), phrase)

    def test_half_a_page_is_half(self):
        plan = voiceaccess.resolve("scroll down half a page")
        self.assertEqual(plan.args, ("down", str(voiceaccess.PAGE_NOTCHES // 2)))

    def test_two_pages_is_twice_a_page(self):
        plan = voiceaccess.resolve("scroll up two pages")
        self.assertEqual(plan.args, ("up", str(voiceaccess.PAGE_NOTCHES * 2)))

    def test_a_count_is_still_a_count(self):
        self.assertEqual(voiceaccess.resolve("scroll down three times").args, ("down", "3"))


class RepeatTests(unittest.TestCase):
    def setUp(self):
        voiceaccess.forget()

    def test_a_little_more_is_half_the_scroll_that_just_happened(self):
        voiceaccess.resolve("scroll down 6")
        plan = voiceaccess.resolve("a little more")
        self.assertIsNotNone(plan)
        self.assertEqual(plan.command, "scroll")
        self.assertEqual(plan.args, ("down", "3"))

    def test_doing_it_again_is_the_same_scroll(self):
        voiceaccess.resolve("scroll up 4")
        self.assertEqual(voiceaccess.resolve("do it again").args, ("up", "4"))

    def test_another_page_goes_one_more_page_in_the_same_direction(self):
        voiceaccess.resolve("scroll up 4")
        self.assertEqual(voiceaccess.resolve("another page").args,
                         ("up", str(voiceaccess.PAGE_NOTCHES)))

    def test_nothing_to_repeat_means_no_match_at_all(self):
        self.assertIsNone(voiceaccess.resolve("a little more"))
        self.assertIsNone(voiceaccess.resolve("do it again"))

    def test_another_page_with_nothing_before_it_goes_down(self):
        self.assertEqual(voiceaccess.resolve("another page").args,
                         ("down", str(voiceaccess.PAGE_NOTCHES)))

    def test_again_is_left_to_the_repeat_command(self):
        """\"again\" says the last answer again, which is a different command."""
        voiceaccess.resolve("scroll down 3")
        self.assertIsNone(voiceaccess.resolve("again"))

    def test_the_window_closes_after_a_while(self):
        voiceaccess.resolve("scroll down 3")
        voiceaccess._LAST_SCROLL["at"] -= voiceaccess.REPEAT_WINDOW_S + 1
        self.assertIsNone(voiceaccess.resolve("a little more"))


class NothingElseIsTakenTests(unittest.TestCase):
    def setUp(self):
        voiceaccess.forget()

    def test_a_sentence_that_only_looks_like_an_instant_command_is_left_to_the_model(self):
        for phrase in ("book a table for two on Friday",
                       "scroll down the page and then click save",
                       "zoom in and tell me what you see"):
            self.assertIsNone(voiceaccess.resolve(phrase), phrase)


if __name__ == "__main__":
    unittest.main()
