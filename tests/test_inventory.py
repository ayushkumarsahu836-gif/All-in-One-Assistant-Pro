"""Everything it can do: one group per thing, and every command in one of them."""
import tempfile
import unittest

from assistant import inventory
from assistant.builds import BUILDS
from assistant.cli import dispatch
from assistant.commands import load_all
from assistant.registry import registry
from tests.helpers import make_context


class GroupTests(unittest.TestCase):
    def setUp(self):
        load_all()

    def test_every_command_is_in_exactly_one_group(self):
        seen = {}
        for title, commands in inventory.GROUPS:
            for name in commands:
                self.assertNotIn(name, seen, name + " is in " + seen.get(name, "") + " and " + title)
                seen[name] = title
        # A command another test registered for its own use is not one a person
        # can say, so it needs no group.
        missing = sorted(command.name for command in registry.all()
                         if command.name not in seen and getattr(command, "category", "") != "test")
        self.assertEqual(missing, [], "commands with no group, so nobody can find them")

    def test_no_group_names_a_command_that_does_not_exist(self):
        stray = []
        for title, commands in inventory.GROUPS:
            for name in commands:
                if registry.get(name) is None:
                    stray.append((title, name))
        self.assertEqual(stray, [], "groups naming commands that are not there")

    def test_every_command_says_which_build_it_arrived_in(self):
        for command in registry.all():
            self.assertTrue(inventory.build_of(command.name).strip(), command.name)

    def test_a_build_is_a_version_number_and_not_a_word(self):
        for name, build in BUILDS.items():
            self.assertRegex(build, r"^\d+\.\d+", name)

    def test_the_groups_are_found_by_the_words_a_person_uses(self):
        self.assertEqual(inventory.find_group("the screen and the pointer"),
                         "The screen and the pointer")
        self.assertEqual(inventory.find_group("screen and pointer"), "The screen and the pointer")
        self.assertEqual(inventory.find_group("the machine"), "The machine")
        self.assertEqual(inventory.find_group("sound"), "Speaking, hearing and sound")
        self.assertEqual(inventory.find_group("programs and windows"), "Programs and windows")
        self.assertEqual(inventory.find_group("nonsense"), "")


class EverythingCommandTests(unittest.TestCase):
    def test_no_group_lists_the_groups_and_how_many_each_holds(self):
        with tempfile.TemporaryDirectory() as tmp:
            context = make_context(tmp)[0]
            result = dispatch("everything", [], context)
        self.assertTrue(result.ok, result.text)
        for title in inventory.group_names():
            self.assertIn(title, result.text)
        self.assertIn("Say everything and a group", result.text)

    def test_one_group_lists_each_command_with_its_build(self):
        with tempfile.TemporaryDirectory() as tmp:
            context = make_context(tmp)[0]
            result = dispatch("everything", ["programs", "and", "windows"], context)
        self.assertTrue(result.ok, result.text)
        self.assertIn("Programs and windows", result.text)
        self.assertIn("since ", result.text)
        self.assertIn("open <", result.text)

    def test_a_group_it_does_not_have_says_which_ones_it_does(self):
        with tempfile.TemporaryDirectory() as tmp:
            context = make_context(tmp)[0]
            result = dispatch("everything", ["poetry"], context)
        self.assertFalse(result.ok)
        self.assertIn("The groups are", result.text)


if __name__ == "__main__":
    unittest.main()
