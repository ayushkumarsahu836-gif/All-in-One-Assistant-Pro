"""Tests for the question asked once a program is open, in that program's terms."""
import unittest

from assistant import followup


class TheQuestionInTheProgramsOwnTermsTests(unittest.TestCase):
    def test_excel_asks_about_spreadsheet_work(self):
        question = followup.question_for("excel")
        self.assertIn("Excel", question)
        self.assertIn("sheet", question.lower())

    def test_word_asks_about_writing(self):
        question = followup.question_for("word")
        self.assertIn("Word", question)
        self.assertIn("document", question.lower())

    def test_the_question_comes_after_the_message_that_opened_it(self):
        said = followup.after_opening("excel", "Opening Microsoft Excel.")
        self.assertTrue(said.startswith("Opening Microsoft Excel."))
        self.assertIn("Excel", said)

    def test_a_program_it_does_not_know_gets_no_question(self):
        # Silence is better than a question about the wrong program: he cannot
        # glance at the screen to see that the app guessed.
        self.assertEqual(followup.question_for("Unigram"), "")
        self.assertEqual(followup.after_opening("Unigram", "Opening Unigram."),
                         "Opening Unigram.")


class TheBrowserQuestionStaysTheBrowsersTests(unittest.TestCase):
    def test_the_browser_gets_a_browser_question(self):
        for name in ("browser", "chrome", "edge", "firefox", "brave", "google chrome"):
            question = followup.question_for(name)
            self.assertIn("web address", question, name)

    def test_no_other_program_is_asked_about_web_addresses(self):
        # The defect he described: a browser-shaped question asked about Excel.
        for name in followup.programs_with_a_question():
            if name in followup.BROWSER_NAMES:
                continue
            question = followup.question_for(name).lower()
            self.assertNotIn("web address", question, name)
            self.assertNotIn("the browser", question, name)


class ClosingInTheSameTermsTests(unittest.TestCase):
    def test_excel_closing_says_what_happens_to_unsaved_work(self):
        said = followup.after_closing("Book1 - Excel", "Asked Book1 - Excel to close.")
        self.assertIn("save", said.lower())

    def test_the_browser_closes_in_its_own_terms(self):
        said = followup.after_closing("Google Chrome", "Asked Google Chrome to close.")
        self.assertIn("tabs", said.lower())
        self.assertNotIn("save or do not save", said.lower())

    def test_a_window_it_does_not_know_says_only_that_it_was_asked(self):
        self.assertEqual(followup.after_closing("Solitaire", "Asked Solitaire to close."),
                         "Asked Solitaire to close.")

    def test_the_closing_line_never_replaces_the_message(self):
        said = followup.after_closing("Excel", "Asked Excel to close.")
        self.assertTrue(said.startswith("Asked Excel to close."))
