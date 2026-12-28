"""His Hindi, read as the command he meant, with no microphone and no model.

Every case here is a sentence a Hindi or Hinglish speaker actually says to this
app, written the way the Hindi speech models write it.
"""
import unittest

from assistant import hinglish
from assistant.commands import load_all
from assistant.registry import registry

#: The command list is the vocabulary a heard word is matched against.
load_all()


class TransliterationTests(unittest.TestCase):
    def test_his_english_words_written_in_hindi_come_back_as_letters(self):
        self.assertEqual(hinglish.to_latin("ओपन नोटपैड"), "opan notapaid")

    def test_a_hindi_verb_is_not_given_a_trailing_a(self):
        self.assertEqual(hinglish.to_latin("खोलो"), "kholo")

    def test_the_last_letter_of_a_word_carries_no_vowel(self):
        self.assertEqual(hinglish.to_latin("बंद"), "band")

    def test_a_greeting_survives_intact(self):
        self.assertEqual(hinglish.to_latin("नमस्ते"), "namaste")

    def test_the_danda_is_a_gap_between_sentences(self):
        self.assertEqual(hinglish.to_latin("हाँ। नहीं"), "haan naheen")

    def test_devanagari_digits_are_digits(self):
        self.assertEqual(hinglish.to_latin("५"), "5")

    def test_english_is_left_exactly_as_it_was(self):
        self.assertFalse(hinglish.has_devanagari("open notepad"))
        self.assertEqual(hinglish.to_command_text("open notepad"), "open notepad")


class SoundTests(unittest.TestCase):
    def test_two_spellings_of_the_same_word_sound_alike(self):
        self.assertEqual(hinglish.key("notapaid"), hinglish.key("notepad"))

    def test_a_verb_sounds_the_same_with_or_without_its_ending(self):
        self.assertEqual(hinglish.key("kholo"), hinglish.key("khol"))

    def test_two_different_words_do_not_sound_alike(self):
        self.assertNotEqual(hinglish.key("kam"), hinglish.key("kholo"))

    def test_the_swapped_letters_hindi_speakers_use_are_folded(self):
        self.assertEqual(hinglish.key2("krom"), hinglish.key2("chrome"))


class CommandTests(unittest.TestCase):
    """The sentence as the app reads it: verb first, in English, spelled right."""

    VOCABULARY = ("open", "close", "stop", "play", "volume", "increase",
                  "settings", "screenshot", "time", "weather", "chrome",
                  "notepad", "youtube", "whatsapp", "music")

    def read(self, said: str) -> str:
        return hinglish.to_command_text(said, self.VOCABULARY)

    def test_the_verb_comes_last_in_hindi_and_first_in_the_command(self):
        self.assertEqual(self.read("नोटपैड खोलो"), "open notepad")

    def test_a_verb_it_can_only_match_by_sound_still_reads(self):
        self.assertEqual(self.read("ओपन नोटपैड"), "open notepad")

    def test_an_app_name_written_in_hindi_finds_the_app(self):
        self.assertEqual(self.read("क्रोम खोलो"), "open chrome")
        self.assertEqual(self.read("यूट्यूब खोलो"), "open youtube")

    def test_a_quantity_and_a_noun_keep_their_order(self):
        self.assertEqual(self.read("आवाज़ बढ़ाओ"), "increase volume")

    def test_the_words_that_carry_no_command_are_dropped(self):
        self.assertEqual(self.read("बंद करो"), "close")
        self.assertEqual(self.read("समय क्या है"), "time")

    def test_two_verbs_meaning_the_same_thing_are_said_once(self):
        self.assertEqual(self.read("नोटपैड खोलो ओपन"), "open notepad")

    def test_a_sentence_it_cannot_read_is_still_a_sentence(self):
        # Nothing is invented: a word it does not know stays as it was heard, so
        # the sentence reaches the sentence layer instead of becoming a guess.
        self.assertEqual(self.read("नमस्ते"), "namaste")

    def test_a_word_with_two_candidates_is_not_snapped_to_either(self):
        # Two known words sound the same, so the heard word is left as it is
        # rather than turned into one of them. A guess here runs the wrong thing.
        self.assertEqual(hinglish.to_command_text("क्रोम", ("chrome", "crome")), "krom")


class ResolutionTests(unittest.TestCase):
    """The end of it: a Hindi sentence reaches the command it names."""

    def test_a_hindi_command_resolves_to_the_command(self):
        import tempfile

        from assistant import cli
        from tests.helpers import make_context

        with tempfile.TemporaryDirectory() as folder:
            ctx, _output, _scripted = make_context(folder)
            name, args = cli.resolve("नोटपैड", ["खोलो"], "नोटपैड खोलो", ctx)
        # Exactly what the same sentence in English resolves to, which is the
        # point: Hindi takes the same path, not a second one.
        self.assertEqual(name, "app")
        self.assertEqual(args, ["notepad"])

    def test_a_hindi_command_reads_as_a_command(self):
        from assistant import dictation

        self.assertTrue(dictation.reads_as_a_command("नोटपैड खोलो"))

    def test_an_english_sentence_is_untouched_by_any_of_this(self):
        from assistant import dictation

        self.assertTrue(dictation.reads_as_a_command("open notepad"))


if __name__ == "__main__":
    unittest.main()
