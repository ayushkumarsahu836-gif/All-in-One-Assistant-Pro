"""Tests for the self-check."""
import tempfile
import unittest
from unittest import mock

from assistant.cli import dispatch
from assistant.commands import doctor_cmd
from assistant.speech import NullBackend, Speaker
from assistant.updates import NoRelease, UpdateError
from tests.helpers import RecordingBackend, make_context


def doctor_text(tmpdir, **kwargs):
    context, _output, _scripted = make_context(tmpdir, **kwargs)
    return dispatch("doctor", [], context)


class DoctorTests(unittest.TestCase):
    def test_it_reports_every_check(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = doctor_text(tmp)
        self.assertTrue(result.ok, result.text)
        for label in ("Python", "System", "Voice", "Settings folder", "GitHub", "Commands"):
            self.assertIn(label, result.text)

    def test_the_python_version_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = doctor_text(tmp)
        self.assertIn("OK       Python", result.text)

    def test_a_voice_is_reported_as_working(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = doctor_text(tmp)
        self.assertIn("recording", result.text)

    def test_the_hearing_line_says_what_hearing_says(self):
        from assistant import hearing

        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            with mock.patch.object(hearing, "describe",
                                   return_value="Hearing is a test line."):
                result = dispatch("doctor", [], context)
        self.assertIn("Hearing", result.text)
        self.assertIn("Hearing is a test line.", result.text)

    def test_hearing_that_can_work_is_reported_as_working(self):
        from assistant import hearing

        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            with mock.patch.object(hearing, "local_ready", return_value=(True, "")):
                result = dispatch("doctor", [], context)
        self.assertIn("OK       Hearing", result.text)

    def test_no_way_to_hear_is_a_warning(self):
        from assistant import hearing

        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            with mock.patch.object(hearing, "local_ready", return_value=(False, "no engine")), \
                    mock.patch.object(hearing, "api_ready", return_value=(False, "no address")):
                result = dispatch("doctor", [], context)
        self.assertIn("WARNING  Hearing", result.text)
        self.assertIn("no engine", result.text)

    def test_no_voice_is_a_warning_not_a_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            context.speaker = Speaker(backend=NullBackend(), enabled=False)
            result = dispatch("doctor", [], context)
        self.assertIn("WARNING  Voice", result.text)
        self.assertIn("Everything the assistant needs is in place", result.text)

    def test_a_folder_that_cannot_be_written_is_a_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            with mock.patch.object(doctor_cmd, "_folder_is_writable", return_value=False):
                result = dispatch("doctor", [], context)
        self.assertIn("MISSING  Settings folder", result.text)
        self.assertIn("Needs attention", result.text)

    def test_an_unreachable_github_is_only_a_warning(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = doctor_text(tmp)
        self.assertIn("WARNING  GitHub", result.text)
        self.assertIn("could not be reached", result.text)

    def test_no_release_yet_is_not_a_problem(self):
        def no_release(url, timeout=1.0):
            raise NoRelease("the project has no published release or tag yet")

        with tempfile.TemporaryDirectory() as tmp:
            result = doctor_text(tmp, fetch=no_release)
        self.assertIn("OK       GitHub", result.text)
        self.assertIn("no published release yet", result.text)

    def test_a_reachable_github_names_the_version(self):
        def one_release(url, timeout=1.0):
            return {"tag_name": "v9.9.9", "html_url": "https://example.invalid"}

        with tempfile.TemporaryDirectory() as tmp:
            result = doctor_text(tmp, fetch=one_release)
        self.assertIn("9.9.9", result.text)

    def test_the_spoken_summary_is_short(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            result = dispatch("doctor", [], context)
        self.assertLess(len(result.spoken), 200)

    def test_the_command_count_is_right(self):
        from assistant.registry import registry

        with tempfile.TemporaryDirectory() as tmp:
            result = doctor_text(tmp)
        self.assertIn(str(len(registry)) + " loaded", result.text)

    def test_it_works_when_the_voice_is_off(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp, speech=False)
            result = dispatch("doctor", [], context)
        self.assertTrue(result.text.strip())
        self.assertIn("Voice", result.text)


if __name__ == "__main__":
    unittest.main()
