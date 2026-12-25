"""The place the weather uses: which one, and where that answer came from."""
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from assistant import place
from assistant.config import Config


def make_config(tmp, **values):
    config = Config.load(str(Path(tmp) / "config.json"))
    for key, value in values.items():
        config.set(key, value)
    return config


class SavedPlaceTests(unittest.TestCase):
    def test_a_new_copy_starts_with_the_place_it_came_with(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = make_config(tmp)
            self.assertEqual(place.saved(config), place.DEFAULT_PLACE)
            self.assertTrue(place.is_the_default(config))

    def test_a_place_he_set_is_used_and_is_not_the_default(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = make_config(tmp)
            said = place.remember(config, "Baripada, Mayurbhanj")
            self.assertEqual(config.get(place.PLACE_KEY), "Baripada, Mayurbhanj")
            self.assertFalse(place.is_the_default(config))
            self.assertEqual(place.saved(config), "Baripada, Mayurbhanj")
            self.assertIn("Baripada, Mayurbhanj", said)

    def test_a_spoken_name_is_tidied_only_in_the_sentence(self):
        # Speech arrives in lower case, and the sentence repeats it, so the
        # sentence capitalises it without changing what was stored.
        with tempfile.TemporaryDirectory() as tmp:
            config = make_config(tmp)
            said = place.remember(config, "baripada, mayurbhanj")
            self.assertIn("Baripada, Mayurbhanj", said)
            self.assertEqual(config.get(place.PLACE_KEY), "baripada, mayurbhanj")

    def test_an_empty_place_asks_for_one_instead_of_saving_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = make_config(tmp)
            said = place.remember(config, "   ")
            self.assertIn("Which place", said)
            self.assertEqual(place.saved(config), place.DEFAULT_PLACE)


class LocateTests(unittest.TestCase):
    def test_the_place_he_named_wins_over_everything(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = make_config(tmp)
            where = place.locate(config, "Puri", finder=lambda: (20.0, 86.0))
            self.assertEqual(where.source, "asked")
            self.assertEqual(where.query, "Puri")

    def test_windows_s_position_is_used_when_it_answers(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = make_config(tmp)
            where = place.locate(config, finder=lambda: (21.94, 86.73))
            self.assertEqual(where.source, "system")
            self.assertEqual(where.query, "21.94,86.73")
            self.assertEqual(where.latitude, 21.94)
            self.assertEqual(place.note_for(where), "")

    def test_the_saved_place_is_used_when_windows_will_not_say(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = make_config(tmp, home_place="Baripada, Mayurbhanj")
            where = place.locate(config, finder=lambda: None)
            self.assertEqual(where.source, "saved")
            self.assertEqual(where.query, "Baripada, Mayurbhanj")
            self.assertEqual(place.note_for(where), "")

    def test_a_broken_locator_does_not_stop_the_weather(self):
        def broken():
            raise RuntimeError("the location service went wrong")

        with tempfile.TemporaryDirectory() as tmp:
            config = make_config(tmp)
            where = place.locate(config, finder=broken)
            self.assertEqual(where.source, "default")
            self.assertEqual(where.query, place.DEFAULT_PLACE)

    def test_a_network_guess_is_said_out_loud_as_a_guess(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = make_config(tmp, home_place="")
            config.set(place.PLACE_KEY, "")
            # A copy with no place at all, which is the only way to reach this.
            with mock.patch.object(place, "saved", return_value=""):
                where = place.locate(config, finder=lambda: None)
            self.assertEqual(where.source, "network")
            self.assertFalse(where.known)
            note = place.note_for(where)
            self.assertIn("guess", note)
            self.assertIn("my place is", note)


class CoordinateTests(unittest.TestCase):
    def test_a_real_answer_is_read(self):
        self.assertEqual(place.parse_coordinates("21.94,86.73"), (21.94, 86.73))
        self.assertEqual(place.parse_coordinates(" 21.94 , 86.73 "), (21.94, 86.73))

    def test_anything_else_is_no_answer_at_all(self):
        for text in ("", "nothing", "21.94", "0,0", "91,86", "21.94,181", "a,b"):
            self.assertIsNone(place.parse_coordinates(text), text)

    def test_windows_is_not_asked_on_another_system(self):
        self.assertIsNone(place.coordinates_from_windows())


class SayingWhichPlaceTests(unittest.TestCase):
    def test_the_default_place_says_it_can_be_changed(self):
        with tempfile.TemporaryDirectory() as tmp:
            said = place.describe_choice(make_config(tmp))
            self.assertIn("Baripada", said)
            self.assertIn("my place is", said)

    def test_a_place_he_set_is_simply_named(self):
        with tempfile.TemporaryDirectory() as tmp:
            said = place.describe_choice(make_config(tmp, home_place="Puri, Odisha"))
            self.assertEqual(said, "Your place is Puri, Odisha.")

    def test_no_place_at_all_asks_for_one(self):
        with tempfile.TemporaryDirectory() as tmp:
            where = place.Where("", "", "network")
            said = place.describe_choice(make_config(tmp), where)
            self.assertIn("I do not know your place", said)


if __name__ == "__main__":
    unittest.main()
