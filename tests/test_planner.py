"""The plan runner: one instruction, several real steps, a stop between them."""
import json
import tempfile
import unittest
from unittest import mock

from assistant import planner
from assistant.cli import dispatch
from assistant.commands import load_all
from assistant.registry import registry
from tests.helpers import make_context

load_all()

GOOD = json.dumps({"steps": ["time", "weather"],
                   "why": "it reads the time, then the weather"})


class ReadingTheAnswerTests(unittest.TestCase):
    def test_a_plain_answer_becomes_a_plan(self):
        plan = planner.parse_answer(GOOD, "the time and the weather")
        self.assertEqual(plan.steps, ("time", "weather"))
        self.assertIn("then the weather", plan.why)

    def test_an_answer_wrapped_in_prose_is_still_read(self):
        text = "Here is the plan:\n```json\n" + GOOD + "\n```\nThat should do it."
        self.assertEqual(planner.parse_answer(text).steps, ("time", "weather"))

    def test_an_answer_that_is_not_a_plan_is_refused(self):
        for text in ("", "I cannot help with that.", "{\"steps\": []}", "[1, 2, 3]"):
            plan = planner.parse_answer(text)
            self.assertFalse(plan.usable, text)
            self.assertTrue(plan.problems)

    def test_a_plan_longer_than_the_limit_is_cut_to_the_limit(self):
        many = json.dumps({"steps": ["time"] * (planner.MAX_STEPS + 5)})
        plan = planner.parse_answer(many)
        self.assertEqual(len(plan.steps), planner.MAX_STEPS)


class CheckingTheStepsTests(unittest.TestCase):
    def test_a_step_that_is_not_a_command_is_refused(self):
        plan = planner.parse_answer(json.dumps({"steps": ["time", "format my disk"]}))
        problems = planner.check(plan, registry)
        self.assertEqual(len(problems), 1)
        self.assertIn("not a command this app has", problems[0])

    def test_a_dangerous_step_is_refused_and_says_plan_not_skill(self):
        plan = planner.parse_answer(json.dumps({"steps": ["closewindow notepad"]}))
        problems = planner.check(plan, registry)
        self.assertEqual(len(problems), 1)
        self.assertIn("a plan may not run it", problems[0])

    def test_the_model_is_told_the_rules(self):
        asked = {}

        def ask(prompt):
            asked["prompt"] = prompt
            return GOOD

        planner.make_plan("the time and the weather", ask, registry)
        self.assertIn("at most", asked["prompt"])
        self.assertIn("Never invent a command", asked["prompt"])
        self.assertIn("JSON only", asked["prompt"])

    def test_a_model_that_cannot_be_asked_is_a_problem_not_a_crash(self):
        def refuse(prompt):
            raise RuntimeError("no key is set")

        plan = planner.make_plan("anything", refuse, registry)
        self.assertFalse(plan.usable)
        self.assertIn("could not be asked", plan.problems[0])


class RunningThePlanTests(unittest.TestCase):
    def plan(self):
        return planner.parse_answer(GOOD, "the time and the weather")

    def test_each_step_runs_in_order_and_reports_what_it_did(self):
        ran = []
        worked, report = planner.run(
            self.plan(), lambda line: ran.append(line) or type("R", (), {"ok": True, "text": "fine"})())
        self.assertTrue(worked)
        self.assertEqual(ran, ["time", "weather"])
        self.assertIn("1. time - fine", report)
        self.assertIn("Done, 2 steps", report)

    def test_a_failed_step_stops_the_plan(self):
        ran = []

        def runner(line):
            ran.append(line)
            return type("R", (), {"ok": line != "time", "text": "no" if line == "time" else ""})()

        worked, report = planner.run(self.plan(), runner)
        self.assertFalse(worked)
        self.assertEqual(ran, ["time"])
        self.assertIn("Stopped at step 1 of 2", report)

    def test_a_stop_between_steps_ends_the_plan_cleanly(self):
        ran = []

        def runner(line):
            ran.append(line)
            return type("R", (), {"ok": True, "text": ""})()

        worked, report = planner.run(self.plan(), runner, should_stop=lambda: len(ran) >= 1)
        self.assertFalse(worked)
        self.assertEqual(ran, ["time"])
        self.assertIn("Stopped before step 2 of 2", report)

    def test_a_step_that_throws_is_a_stop_with_its_reason(self):
        def runner(line):
            raise RuntimeError("the microphone is busy")

        worked, report = planner.run(self.plan(), runner)
        self.assertFalse(worked)
        self.assertIn("microphone is busy", report)


class PlanCommandTests(unittest.TestCase):
    def run_plan(self, answer, reply="yes"):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp, answers=[reply])
            with mock.patch("assistant.commands.ai_cmd.ai.ask", return_value=answer):
                result = dispatch("plan", ["the", "time", "and", "the", "weather"], context)
            return result, " ".join(output)

    def test_a_plan_is_shown_then_run_on_a_yes(self):
        result, shown = self.run_plan(GOOD)
        self.assertTrue(result.ok)
        self.assertIn("1. time", shown)
        self.assertIn("2. weather", shown)
        self.assertIn("Done, 2 steps", result.text)

    def test_nothing_runs_without_a_yes(self):
        result, shown = self.run_plan(GOOD, reply="no")
        self.assertFalse(result.ok)
        self.assertIn("Not run", result.text)
        self.assertIn("The plan for", shown)

    def test_a_plan_with_a_forbidden_step_never_asks_and_never_runs(self):
        bad = json.dumps({"steps": ["time", "shutdown"]})
        result, shown = self.run_plan(bad)
        self.assertFalse(result.ok)
        self.assertIn("cannot run that plan", result.text)

    def test_an_instruction_with_nothing_in_it_says_what_to_type(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            result = dispatch("plan", [], context)
        self.assertFalse(result.ok)
        self.assertIn("What should I do", result.text)


if __name__ == "__main__":
    unittest.main()
