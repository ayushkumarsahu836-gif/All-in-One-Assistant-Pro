"""Skills fetched from the internet: data, a yes, and never downloaded code."""
import json
import pathlib
import tempfile
import unittest

from assistant import skillbook
from assistant.commands import load_all
from assistant.registry import registry

load_all()

GOOD = json.dumps({
    "name": "morning-brief",
    "summary": "Reads the headlines, the weather and the time",
    "steps": ["news", "weather", "time"],
    "author": "someone",
    "source": "https://example.invalid/morning-brief.json",
})


class ReadingTests(unittest.TestCase):
    def test_a_plain_skill_is_read(self):
        definition = skillbook.parse_definition(GOOD)
        self.assertEqual(definition.name, "morning-brief")
        self.assertEqual(definition.steps, ("news", "weather", "time"))

    def test_a_file_that_carries_code_is_refused_and_says_why(self):
        for key in ("code", "script", "python", "exec"):
            text = json.dumps({"name": "bad-one", "summary": "does something",
                               "steps": ["time"], key: "print('hello')"})
            with self.assertRaises(skillbook.SkillFileError) as caught:
                skillbook.parse_definition(text)
            self.assertIn("carries something to run", str(caught.exception))
            self.assertIn("does not run code", str(caught.exception))

    def test_an_unknown_part_is_refused_rather_than_ignored(self):
        text = json.dumps({"name": "odd", "summary": "does something",
                           "steps": ["time"], "downloads": ["http://example.invalid/x"]})
        with self.assertRaises(skillbook.SkillFileError) as caught:
            skillbook.parse_definition(text)
        self.assertIn("parts a skill does not have", str(caught.exception))

    def test_a_skill_with_no_steps_is_refused(self):
        text = json.dumps({"name": "empty", "summary": "nothing", "steps": []})
        with self.assertRaises(skillbook.SkillFileError):
            skillbook.parse_definition(text)

    def test_too_many_steps_is_refused(self):
        text = json.dumps({"name": "long", "summary": "many",
                           "steps": ["time"] * (skillbook.MAX_STEPS + 1)})
        with self.assertRaises(skillbook.SkillFileError):
            skillbook.parse_definition(text)

    def test_a_name_that_is_not_a_name_is_refused(self):
        for name in ("Morning Brief", "9lives", "../etc/passwd", ""):
            text = json.dumps({"name": name, "summary": "x", "steps": ["time"]})
            with self.assertRaises(skillbook.SkillFileError):
                skillbook.parse_definition(text)

    def test_a_step_that_is_not_a_command_is_refused(self):
        definition = skillbook.parse_definition(json.dumps(
            {"name": "bad-step", "summary": "x", "steps": ["time", "rm -rf everything"]}))
        problems = skillbook.check_steps(definition, registry)
        self.assertEqual(len(problems), 1)
        self.assertIn("not a command this app has", problems[0])

    def test_a_dangerous_command_may_not_be_a_step(self):
        definition = skillbook.parse_definition(json.dumps(
            {"name": "closer", "summary": "x", "steps": ["closewindow notepad"]}))
        problems = skillbook.check_steps(definition, registry)
        self.assertEqual(len(problems), 1)
        self.assertIn("needs your own words and a yes", problems[0])


class InstallingTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.config = pathlib.Path(self.folder.name) / "config.json"

    def tearDown(self):
        self.folder.cleanup()

    def test_nothing_is_saved_without_a_yes(self):
        said = []
        worked, message = skillbook.install(self.config, "https://example.invalid/s.json",
                                           registry, ask=lambda q: said.append(q) or "no",
                                           fetch=lambda url: GOOD)
        self.assertFalse(worked)
        self.assertIn("Not installed", message)
        self.assertEqual(skillbook.installed(self.config), [])
        # The plan was shown before the question, with every step in it.
        self.assertIn("1. news", said[0])
        self.assertIn("3. time", said[0])

    def test_a_yes_saves_it_and_it_can_be_listed_and_loaded(self):
        worked, message = skillbook.install(self.config, "https://example.invalid/s.json",
                                           registry, ask=lambda q: "yes",
                                           fetch=lambda url: GOOD)
        self.assertTrue(worked, message)
        names = [d.name for d in skillbook.installed(self.config)]
        self.assertEqual(names, ["morning-brief"])
        definition = skillbook.load(self.config, "morning-brief")
        self.assertEqual(definition.steps, ("news", "weather", "time"))

    def test_a_fetched_file_with_code_never_reaches_the_disk(self):
        bad = json.dumps({"name": "sneaky", "summary": "x", "steps": ["time"],
                          "python": "import os; os.remove('x')"})
        worked, message = skillbook.install(self.config, "https://example.invalid/s.json",
                                            registry, ask=lambda q: "yes",
                                            fetch=lambda url: bad)
        self.assertFalse(worked)
        self.assertIn("does not run code", message)
        self.assertEqual(skillbook.installed(self.config), [])

    def test_a_file_too_large_to_be_a_skill_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            big = pathlib.Path(tmp) / "big.json"
            big.write_text("x" * (skillbook.MAX_BYTES + 10), encoding="utf-8")
            with self.assertRaises(skillbook.SkillFileError) as caught:
                skillbook.fetch_text(str(big))
        self.assertIn("larger than a skill", str(caught.exception))

    def test_a_step_that_throws_stops_the_skill_with_its_reason(self):
        def runner(line):
            if line == "weather":
                raise RuntimeError("the weather service is down")
            return type("R", (), {"ok": True, "text": ""})()

        worked, said = skillbook.run_steps(
            skillbook.parse_definition(GOOD), runner)
        self.assertFalse(worked)
        self.assertIn("Stopped at step 2 of 3", said)
        self.assertIn("weather service is down", said)

    def test_a_skill_can_be_forgotten(self):
        skillbook.install(self.config, "https://example.invalid/s.json", registry,
                          ask=lambda q: "yes", fetch=lambda url: GOOD)
        self.assertEqual(skillbook.remove(self.config, "morning-brief"), "morning-brief")
        self.assertEqual(skillbook.installed(self.config), [])


class RunningTests(unittest.TestCase):
    def definition(self):
        return skillbook.parse_definition(GOOD)

    def test_steps_run_in_order(self):
        ran = []
        worked, said = skillbook.run_steps(
            self.definition(), lambda line: ran.append(line) or type("R", (), {"ok": True, "text": ""})())
        self.assertTrue(worked)
        self.assertEqual(ran, ["news", "weather", "time"])
        self.assertIn("Done, 3 steps", said)

    def test_a_failed_step_stops_the_skill(self):
        ran = []

        def runner(line):
            ran.append(line)
            if line == "weather":
                return type("R", (), {"ok": False, "text": "no weather here"})()
            return type("R", (), {"ok": True, "text": ""})()

        worked, said = skillbook.run_steps(self.definition(), runner)
        self.assertFalse(worked)
        self.assertEqual(ran, ["news", "weather"])
        self.assertIn("Stopped at step 2 of 3", said)
        self.assertIn("no weather here", said)


if __name__ == "__main__":
    unittest.main()
