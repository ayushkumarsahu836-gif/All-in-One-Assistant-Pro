"""Tests for the skills layer: staging, reviewing, installing, loading.

A skill file is real Python, so these tests write real files into a temporary
folder and load them. Nothing here touches the assistant's own source.
"""
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from assistant import skills
from assistant.cli import dispatch, load_user_skills
from assistant.commands import skills_cmd
from assistant.config import Config
from assistant.registry import registry
from assistant.result import ok
from tests.helpers import make_context

GOOD = '''"""A tiny skill used by the tests."""
from assistant.result import ok

SKILL = {
    "name": "vowels",
    "summary": "Counts the vowels in the words you type.",
    "usage": "vowels <text>",
    "example": "vowels hello",
}


def run(ctx, args):
    text = " ".join(args)
    count = sum(1 for letter in text.lower() if letter in "aeiou")
    return ok(str(count) + " vowels.")
'''

NO_HEADER = '''def run(ctx, args):
    return ok("nothing")
'''

BAD_NAME = '''SKILL = {"name": "Not Allowed", "summary": "x", "usage": "x"}
def run(ctx, args):
    return ok("x")
'''

NO_RUN = '''SKILL = {"name": "no_run", "summary": "x", "usage": "no_run"}
value = 1
'''


class ReviewTests(unittest.TestCase):
    def test_a_good_file_reviews_cleanly(self):
        info = skills.review(GOOD)
        self.assertEqual(info["name"], "vowels")
        self.assertTrue(info["defines_run"])
        self.assertEqual(info["risky"], [])
        self.assertIn("hello", info["example"])

    def test_a_file_without_a_header_is_refused(self):
        with self.assertRaises(skills.SkillError):
            skills.review(NO_HEADER)

    def test_a_name_that_is_not_a_command_name_is_refused(self):
        with self.assertRaises(skills.SkillError):
            skills.review(BAD_NAME)

    def test_a_risky_import_is_pointed_out(self):
        text = GOOD.replace('"""A tiny skill used by the tests."""', "import subprocess")
        info = skills.review(text)
        self.assertIn("subprocess", info["risky"])
        self.assertIn("Careful", skills.describe(text))

    def test_the_description_is_plain_words(self):
        text = skills.describe(GOOD)
        self.assertIn("Counts the vowels", text)
        self.assertIn("Size:", text)

    def test_code_is_taken_out_of_a_fenced_answer(self):
        answer = "Here you are:\n```python\n" + GOOD + "```\nThat should do it."
        code = skills.clean_code(answer)
        self.assertTrue(code.startswith('"""A tiny skill'))
        self.assertNotIn("```", code)

    def test_chatter_before_the_code_is_dropped(self):
        answer = "Sure, here is the file.\n\n" + GOOD
        self.assertTrue(skills.clean_code(answer).startswith('"""A tiny skill'))


class StagingTests(unittest.TestCase):
    def test_a_candidate_goes_to_the_staging_folder_not_the_live_one(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = Path(tmp) / "config.json"
            path = skills.stage_candidate(config, "vowels", GOOD)
            self.assertEqual(path.parent, skills.staging_dir(config))
            self.assertFalse((skills.skills_dir(config) / "vowels.py").exists())
            self.assertEqual(skills.load_skills(config), [])

    def test_a_bad_name_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = Path(tmp) / "config.json"
            with self.assertRaises(skills.SkillError):
                skills.stage_candidate(config, "Not A Name", GOOD)

    def test_an_enormous_file_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = Path(tmp) / "config.json"
            with self.assertRaises(skills.SkillError):
                skills.stage_candidate(config, "big", GOOD + ("# padding\n" * 3000))

    def test_installing_moves_it_into_the_live_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = Path(tmp) / "config.json"
            skills.stage_candidate(config, "vowels", GOOD)
            target = skills.install(config, "vowels")
            self.assertTrue(target.exists())
            self.assertEqual(skills.staged(config), [])
            loaded = skills.load_skills(config)
            self.assertEqual([skill.name for skill in loaded], ["vowels"])

    def test_installing_something_that_is_not_there_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = Path(tmp) / "config.json"
            with self.assertRaises(skills.SkillError):
                skills.install(config, "nothing")

    def test_removing_takes_it_away(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = Path(tmp) / "config.json"
            skills.stage_candidate(config, "vowels", GOOD)
            skills.install(config, "vowels")
            skills.remove(config, "vowels")
            self.assertEqual(skills.load_skills(config), [])

    def test_a_broken_file_is_skipped_not_fatal(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = Path(tmp) / "config.json"
            folder = skills.skills_dir(config)
            folder.mkdir(parents=True)
            (folder / "broken.py").write_text("this is not python(")
            (folder / "good.py").write_text(GOOD)
            loaded = skills.load_skills(config)
            self.assertEqual([skill.name for skill in loaded], ["vowels"])


class SkillsCommandTests(unittest.TestCase):
    def test_the_list_is_empty_at_first(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            result = dispatch("skills", [], context)
        self.assertTrue(result.ok)
        self.assertIn("no skills yet", result.text)

    def test_a_waiting_skill_is_listed_but_not_installed(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            skills.stage_candidate(context.config.path, "vowels", GOOD)
            result = dispatch("skills", [], context)
            self.assertIn("Waiting to be installed", result.text)
            self.assertIn("vowels", result.text)
            self.assertFalse((skills.skills_dir(context.config.path) / "vowels.py").exists())

    def test_installing_asks_first_and_can_be_cancelled(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, scripted = make_context(tmp, answers=["no"])
            skills.stage_candidate(context.config.path, "vowels", GOOD)
            result = dispatch("skills", ["install", "vowels"], context)
            self.assertIn("Cancelled", result.text)
            self.assertFalse((skills.skills_dir(context.config.path) / "vowels.py").exists())
        self.assertTrue(any("What this skill does" in line for line in output))

    def test_installing_after_a_yes_puts_it_in_place(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp, answers=["yes"])
            skills.stage_candidate(context.config.path, "vowels", GOOD)
            result = dispatch("skills", ["install", "vowels"], context)
            self.assertTrue(result.ok, result.text)
            self.assertTrue((skills.skills_dir(context.config.path) / "vowels.py").exists())

    def test_installing_something_that_is_not_there(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp, answers=["yes"])
            result = dispatch("skills", ["install", "ghost"], context)
        self.assertFalse(result.ok)
        self.assertIn("no staged skill", result.text)

    def test_installing_with_no_name_lists_what_is_waiting(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            skills.stage_candidate(context.config.path, "vowels", GOOD)
            result = dispatch("skills", ["install"], context)
        self.assertFalse(result.ok)
        self.assertIn("vowels", result.text)


class ProposeTests(unittest.TestCase):
    def tearDown(self):
        registry.remove("vowels")

    def test_a_proposal_with_no_answer_waits_in_staging(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            context.config.set("ai_model", "test-model")
            with mock.patch.object(skills_cmd.ai, "ask", return_value=GOOD) as asked:
                result = dispatch("propose", ["count", "vowels"], context)
            staged = skills.staged(context.config.path)
            self.assertTrue(result.ok, result.text)
            self.assertEqual(len(staged), 1)
            self.assertEqual(staged[0].stem, "vowels")
            self.assertEqual(skills.load_skills(context.config.path), [])
            self.assertIn("staging", result.text)
            self.assertNotIn("vowels", registry)
        asked.assert_called_once()

    def test_one_yes_installs_it_and_says_how_to_use_it(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, scripted = make_context(tmp, answers=["yes"])
            context.config.set("ai_model", "test-model")
            with mock.patch.object(skills_cmd.ai, "ask", return_value=GOOD):
                result = dispatch("propose", ["count", "vowels"], context)
            self.assertTrue(result.ok, result.text)
            self.assertIn("Added vowels", result.text)
            self.assertIn("Use it with: vowels <text>", result.text)
            self.assertIn("works now", result.text)
            self.assertIn("vowels", registry)
            self.assertEqual(skills.staged(context.config.path), [])
            self.assertEqual(len(scripted.prompts), 1)
            self.assertIn("Add vowels now?", scripted.prompts[0])
            used = dispatch("vowels", ["hello"], context)
            self.assertIn("2 vowels", used.text)

    def test_a_no_at_the_end_leaves_it_uninstalled(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, scripted = make_context(tmp, answers=["no"])
            context.config.set("ai_model", "test-model")
            with mock.patch.object(skills_cmd.ai, "ask", return_value=GOOD):
                result = dispatch("propose", ["count", "vowels"], context)
            self.assertTrue(result.ok, result.text)
            self.assertIn("staging", result.text)
            self.assertEqual(len(skills.staged(context.config.path)), 1)
            self.assertNotIn("vowels", registry)
            self.assertEqual(len(scripted.prompts), 1)

    def test_a_proposal_without_a_model_says_so(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            result = dispatch("propose", ["count", "vowels"], context)
        self.assertFalse(result.ok)
        self.assertIn("No AI model is set up", result.text)

    def test_a_useless_answer_is_refused_and_nothing_is_saved(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            context.config.set("ai_model", "test-model")
            with mock.patch.object(skills_cmd.ai, "ask", return_value="I cannot do that."):
                result = dispatch("propose", ["something"], context)
            self.assertFalse(result.ok)
            self.assertEqual(skills.staged(context.config.path), [])
        self.assertIn("Nothing was saved", result.text)

    def test_a_model_error_is_a_plain_message(self):
        from assistant.ai import AIError

        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            context.config.set("ai_model", "test-model")
            with mock.patch.object(skills_cmd.ai, "ask", side_effect=AIError("nothing answered")):
                result = dispatch("propose", ["something"], context)
        self.assertFalse(result.ok)
        self.assertIn("could not write it", result.text)


class OneApprovalTests(unittest.TestCase):
    """One yes does the whole job: install, register, list, say how to use it."""

    def tearDown(self):
        registry.remove("vowels")

    def test_install_asks_once_and_then_works_in_the_same_session(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, scripted = make_context(tmp, answers=["yes"])
            skills.stage_candidate(context.config.path, "vowels", GOOD)
            result = dispatch("skills", ["install", "vowels"], context)
            self.assertTrue(result.ok, result.text)
            self.assertEqual(len(scripted.prompts), 1)
            self.assertIn("vowels", registry)
            self.assertIn("Added vowels", result.text)
            self.assertIn("works now", result.text)
            used = dispatch("vowels", ["hello", "there"], context)
            self.assertIn("4 vowels", used.text)

    def test_the_summary_line_says_what_it_does(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp, answers=["yes"])
            skills.stage_candidate(context.config.path, "vowels", GOOD)
            result = dispatch("skills", ["install", "vowels"], context)
        self.assertIn("Counts the vowels", result.text)

    def test_removing_takes_it_out_of_the_command_list_at_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, scripted = make_context(tmp, answers=["yes", "yes"])
            skills.stage_candidate(context.config.path, "vowels", GOOD)
            dispatch("skills", ["install", "vowels"], context)
            self.assertIn("vowels", registry)
            removed = dispatch("skills", ["remove", "vowels"], context)
            self.assertTrue(removed.ok, removed.text)
            self.assertNotIn("vowels", registry)
            self.assertEqual(len(scripted.prompts), 1)

    def test_listing_shows_it_right_after_installing(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp, answers=["yes"])
            skills.stage_candidate(context.config.path, "vowels", GOOD)
            dispatch("skills", ["install", "vowels"], context)
            listed = dispatch("skills", [], context)
        self.assertIn("vowels", listed.text)
        self.assertIn("Counts the vowels", listed.text)


class LoadingTests(unittest.TestCase):
    def test_an_installed_skill_becomes_a_command(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = Config.load(str(Path(tmp) / "config.json"))
            skills.stage_candidate(config.path, "vowels", GOOD)
            skills.install(config.path, "vowels")
            added = load_user_skills(config)
            self.assertEqual(added, 1)
            self.assertIn("vowels", registry)
            context, _output, _scripted = make_context(tmp)
            result = dispatch("vowels", ["hello"], context)
            self.assertTrue(result.ok)
            self.assertIn("2 vowels", result.text)

    def test_a_skill_never_shadows_a_real_command(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = Config.load(str(Path(tmp) / "config.json"))
            text = GOOD.replace('"vowels"', '"time"')
            skills.stage_candidate(config.path, "time", text)
            skills.install(config.path, "time")
            added = load_user_skills(config)
            self.assertEqual(added, 0)
            self.assertEqual(registry.get("time").summary, "Reads out the date and the time.")


if __name__ == "__main__":
    unittest.main()
