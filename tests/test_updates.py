"""Tests for the update check. No test ever touches the network."""
import tempfile
import unittest
import urllib.error
from unittest import mock

from assistant import __version__, updates
from assistant.cli import dispatch
from assistant.updates import UpdateError
from tests.helpers import make_context


def offline(url, timeout=1.0):
    raise UpdateError("the network could not be reached")


def release(tag, url="https://example.invalid/release"):
    return lambda target, timeout=1.0: {"tag_name": tag, "html_url": url}


class VersionTests(unittest.TestCase):
    def test_versions_are_compared_as_numbers(self):
        self.assertEqual(updates.version_tuple("v1.2.3"), (1, 2, 3))
        self.assertEqual(updates.version_tuple("1.2"), (1, 2, 0))
        self.assertTrue(updates.is_newer("v1.2.0", "1.1.0"))
        self.assertFalse(updates.is_newer("v1.1.0", "1.1.0"))
        self.assertFalse(updates.is_newer("1.0.9", "1.1.0"))

    def test_ten_beats_nine(self):
        self.assertTrue(updates.is_newer("1.10.0", "1.9.0"))


class CheckTests(unittest.TestCase):
    def test_offline_says_it_could_not_check(self):
        message = updates.check(offline)
        self.assertIn("could not check", message)
        self.assertIn(__version__, message)

    def test_a_newer_version_comes_with_its_link(self):
        message = updates.check(release("v9.9.9", "https://example.invalid/new"))
        self.assertIn("newer version", message)
        self.assertIn("9.9.9", message)
        self.assertIn("https://example.invalid/new", message)

    def test_a_newer_version_opens_the_release_page(self):
        opened = []

        def opener(url):
            opened.append(url)
            return True, "Opening " + url

        message = updates.check(release("v9.9.9", "https://example.invalid/new"), opener)
        self.assertEqual(opened, ["https://example.invalid/new"])
        self.assertIn("release page is open", message)

    def test_a_browser_that_will_not_open_is_still_told_plainly(self):
        message = updates.check(release("v9.9.9", "https://example.invalid/new"),
                                lambda url: (False, "no browser here"))
        self.assertIn("browser did not open it", message)
        self.assertIn("https://example.invalid/new", message)

    def test_installing_over_the_old_one_keeps_the_settings(self):
        message = updates.check(release("v9.9.9"))
        self.assertIn("keeps your settings", message)

    def test_nothing_is_opened_when_this_is_the_newest(self):
        opened = []
        updates.check(release("v" + __version__), lambda url: opened.append(url) or (True, ""))
        self.assertEqual(opened, [])

    def test_the_newest_version_says_so(self):
        message = updates.check(release("v" + __version__))
        self.assertIn("newest version", message)

    def test_it_never_says_it_will_install_anything(self):
        for message in (updates.check(offline), updates.check(release("v9.9.9"))):
            self.assertIn("Automatic updates are not enabled", message)

    def test_tags_are_used_when_there_is_no_release(self):
        def fetch(url, timeout=1.0):
            if url == updates.RELEASES_URL:
                raise UpdateError("the project has no published release yet")
            return [{"name": "v1.0.0"}, {"name": "v9.0.0"}]

        message = updates.check(fetch)
        self.assertIn("9.0.0", message)

    def test_no_release_and_no_tag_is_explained(self):
        def fetch(url, timeout=1.0):
            if url == updates.RELEASES_URL:
                raise UpdateError("the project has no published release yet")
            return []

        message = updates.check(fetch)
        self.assertIn("no published release yet", message)

    def test_a_broken_answer_is_not_a_crash(self):
        self.assertIn("could not check", updates.check(lambda url, timeout=1.0: "not a dictionary"))


class FetchTests(unittest.TestCase):
    def test_a_missing_release_becomes_a_plain_message(self):
        error = urllib.error.HTTPError(updates.RELEASES_URL, 404, "Not Found", {}, None)
        with mock.patch("urllib.request.urlopen", side_effect=error):
            with self.assertRaises(UpdateError) as caught:
                updates.fetch_json(updates.RELEASES_URL)
        self.assertIn("no published release", str(caught.exception))

    def test_a_server_error_is_reported_with_its_code(self):
        error = urllib.error.HTTPError(updates.TAGS_URL, 500, "Server Error", {}, None)
        with mock.patch("urllib.request.urlopen", side_effect=error):
            with self.assertRaises(UpdateError) as caught:
                updates.fetch_json(updates.TAGS_URL)
        self.assertIn("500", str(caught.exception))

    def test_no_network_is_reported(self):
        with mock.patch("urllib.request.urlopen", side_effect=urllib.error.URLError("down")):
            with self.assertRaises(UpdateError) as caught:
                updates.fetch_json(updates.RELEASES_URL)
        self.assertIn("network could not be reached", str(caught.exception))

    def test_rubbish_is_reported(self):
        response = mock.MagicMock()
        response.read.return_value = b"not json"
        response.__enter__ = lambda self: self
        response.__exit__ = lambda self, *args: False
        with mock.patch("urllib.request.urlopen", return_value=response):
            with self.assertRaises(UpdateError):
                updates.fetch_json(updates.RELEASES_URL)


class UpdateCommandTests(unittest.TestCase):
    def test_the_command_uses_the_context_fetch(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            result = dispatch("update", [], context)
        self.assertTrue(result.ok, result.text)
        self.assertIn("could not check", result.text)

    def test_the_command_reports_a_newer_version(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp, fetch=release("v9.9.9", "https://example.invalid/x"))
            result = dispatch("update", [], context)
        self.assertIn("9.9.9", result.text)
        self.assertIn("https://example.invalid/x", result.text)


if __name__ == "__main__":
    unittest.main()
