"""The build workflow, as a file that can be read.

These tests read the workflow text. They do not run GitHub Actions, and a green
run here says nothing about whether a build on a runner succeeds; the point is
that the three systems are asked for, that every job runs the tests first, and
that nothing in the workflow starts the program it built.
"""
from __future__ import annotations

import pathlib
import unittest

WORKFLOW = pathlib.Path(__file__).resolve().parent.parent / ".github" / "workflows" / "build-installer.yml"


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.text = WORKFLOW.read_text(encoding="utf-8")

    def test_the_file_is_there(self):
        self.assertTrue(WORKFLOW.exists())

    def test_all_three_systems_are_built(self):
        for runner in ("windows-latest", "ubuntu-latest", "macos-latest"):
            self.assertIn("runs-on: " + runner, self.text)

    def test_every_job_runs_the_tests_before_building(self):
        self.assertEqual(self.text.count("python -m unittest discover -s tests -t ."), 3)

    def test_the_installer_is_attached_only_for_a_tag(self):
        self.assertIn("startsWith(github.ref, 'refs/tags/v')", self.text)

    def test_the_built_program_is_never_started(self):
        for line in self.text.splitlines():
            stripped = line.strip()
            self.assertFalse(stripped.startswith("./dist/"), stripped)
            self.assertNotIn("dist/All-in-One-Assistant-Pro --", stripped)
            self.assertNotIn("start dist", stripped)

    def test_it_is_triggered_by_a_tag_or_by_hand(self):
        self.assertIn('      - "v*"', self.text)
        self.assertIn("workflow_dispatch:", self.text)


if __name__ == "__main__":
    unittest.main()
