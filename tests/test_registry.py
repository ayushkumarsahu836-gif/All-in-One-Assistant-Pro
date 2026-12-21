"""Tests for the command registry and the line parser."""
import unittest

from assistant.registry import Command, ParseError, Registry, parse_line


class ParseLineTests(unittest.TestCase):
    def test_empty_line(self):
        self.assertEqual(parse_line("   "), (None, [], ""))

    def test_words(self):
        name, args, raw = parse_line("note add buy milk")
        self.assertEqual(name, "note")
        self.assertEqual(args, ["add", "buy", "milk"])
        self.assertEqual(raw, "note add buy milk")

    def test_quoted_windows_path_keeps_backslashes(self):
        name, args, _ = parse_line('open "C:\\Users\\Me\\My Documents"')
        self.assertEqual(name, "open")
        self.assertEqual(args, ["C:\\Users\\Me\\My Documents"])

    def test_unquoted_windows_path_keeps_backslashes(self):
        _name, args, _ = parse_line("open C:\\Users\\Me")
        self.assertEqual(args, ["C:\\Users\\Me"])

    def test_single_quotes_group_words(self):
        _name, args, _ = parse_line("note add 'call the trainer'")
        self.assertEqual(args, ["add", "call the trainer"])

    def test_unbalanced_quote_is_a_parse_error(self):
        with self.assertRaises(ParseError):
            parse_line('open "C:\\Users')


class RegistryTests(unittest.TestCase):
    def setUp(self):
        self.registry = Registry()

    def test_register_and_look_up(self):
        @self.registry.command("hello", "Says hello.", "hello", category="test")
        def handler(context, args):
            return None

        self.assertIn("hello", self.registry)
        self.assertIs(self.registry.get("hello").handler, handler)

    def test_look_up_is_case_insensitive(self):
        self.registry.command("hello", "Says hello.", "hello")(lambda c, a: None)
        self.assertIsNotNone(self.registry.get("HELLO"))

    def test_alias_look_up(self):
        self.registry.command("hello", "Says hello.", "hello", aliases=("hi",))(lambda c, a: None)
        self.assertEqual(self.registry.get("hi").name, "hello")

    def test_duplicate_name_is_refused(self):
        self.registry.command("hello", "Says hello.", "hello")(lambda c, a: None)
        with self.assertRaises(ValueError):
            self.registry.command("hello", "Again.", "hello")(lambda c, a: None)

    def test_alias_clash_is_refused(self):
        self.registry.command("hello", "Says hello.", "hello", aliases=("hi",))(lambda c, a: None)
        with self.assertRaises(ValueError):
            self.registry.command("greet", "Greets.", "greet", aliases=("hi",))(lambda c, a: None)

    def test_suggestions_for_a_typo(self):
        self.registry.command("battery", "Battery.", "battery")(lambda c, a: None)
        self.assertIn("battery", self.registry.suggest("battry"))

    def test_categories_are_grouped_and_sorted(self):
        self.registry.command("a", "A.", "a", category="zebra")(lambda c, a: None)
        self.registry.command("b", "B.", "b", category="alpha")(lambda c, a: None)
        self.assertEqual(list(self.registry.by_category()), ["alpha", "zebra"])

    def test_names_are_sorted(self):
        self.registry.command("z", "Z.", "z")(lambda c, a: None)
        self.registry.command("a", "A.", "a")(lambda c, a: None)
        self.assertEqual(self.registry.names(), ["a", "z"])

    def test_command_without_a_name_is_refused(self):
        with self.assertRaises(ValueError):
            self.registry.add(Command(name="", summary="x", usage="x", handler=lambda c, a: None))


if __name__ == "__main__":
    unittest.main()
